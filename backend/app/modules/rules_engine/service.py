from __future__ import annotations

import copy
import re
import uuid
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ApiError
from app.modules.admin_auth.audit import write_audit_log
from app.modules.rules_engine.evaluator import evaluate_eligibility
from app.modules.rules_engine.flowchart import compile_flowchart
from app.modules.rules_engine.models import CourseAlias, RuleSet
from app.modules.rules_engine.schemas import (
    ActiveRuleSetResponse,
    CourseAliasCreateRequest,
    CourseAliasPatchRequest,
    CourseType,
    FlowchartResponse,
    MatrixPeriodSummary,
    RuleConfigV31,
    RuleSetCreateRequest,
    RuleSetDraftPatchRequest,
    RuleSetPublishRequest,
    RuleSetRecordResponse,
    RuleStatus,
    SimulateDiffResponse,
    StandardMatrixRow,
)
from app.modules.rules_engine.simulator import (
    STANDARD_PERIODS,
    STANDARD_SIMULATION_PROFILES,
    simulate_config_diff,
)


class RulesEngineService:
    """Database-backed lifecycle service for versioned internship rules."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_published_rule_set(self) -> RuleSet | None:
        stmt = (
            select(RuleSet)
            .where(RuleSet.status == "PUBLISHED")
            .order_by(RuleSet.created_at.desc())
            .limit(1)
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def get_published_or_404(self) -> RuleSet:
        rs = await self.get_published_rule_set()
        if rs is None:
            raise ApiError(
                status_code=404,
                code="ACTIVE_RULE_SET_NOT_FOUND",
                message="Yayınlanmış aktif bir kural seti bulunamadı.",
            )
        return rs

    async def get_rule_set_or_404(self, rule_id: str) -> RuleSet:
        rs = await self.db.get(RuleSet, rule_id)
        if rs is None:
            raise ApiError(
                status_code=404,
                code="RULE_NOT_FOUND",
                message="Kural seti bulunamadı.",
            )
        return rs

    def build_active_response(self, rs: RuleSet) -> ActiveRuleSetResponse:
        config = RuleConfigV31.model_validate(rs.config_json)
        eval_date = date.today()
        matrix_rows: list[StandardMatrixRow] = []

        for profile in STANDARD_SIMULATION_PROFILES:
            student_input = profile.student_input.model_copy(
                update={"target_periods": STANDARD_PERIODS, "evaluation_date": eval_date}
            )
            result = evaluate_eligibility(config, student_input)
            matrix_rows.append(
                StandardMatrixRow(
                    profile_id=profile.profile_id,
                    profile_label=profile.profile_label,
                    overall_status=result.overall_status,
                    periods=[
                        MatrixPeriodSummary(
                            period_id=p.period_id,
                            status=p.status,
                            max_count_info=p.max_count_info,
                            reason=p.reason,
                            overridden_by=p.overridden_by,
                        )
                        for p in result.periods
                    ],
                )
            )

        base_data = RuleSetRecordResponse.model_validate(rs).model_dump()
        return ActiveRuleSetResponse(**base_data, standard_matrix=matrix_rows)

    async def build_active_flowchart(self) -> FlowchartResponse:
        rs = await self.get_published_or_404()
        config = RuleConfigV31.model_validate(rs.config_json)
        return compile_flowchart(config, rule_set_id=rs.id, version_tag=rs.version_tag)

    async def list_rule_sets(
        self,
        *,
        status_filter: RuleStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[RuleSet], int]:
        count_stmt = select(func.count(RuleSet.id))
        list_stmt = select(RuleSet)
        if status_filter is not None:
            count_stmt = count_stmt.where(RuleSet.status == status_filter)
            list_stmt = list_stmt.where(RuleSet.status == status_filter)

        total = int((await self.db.execute(count_stmt)).scalar_one() or 0)
        items = list(
            (
                await self.db.execute(
                    list_stmt.order_by(RuleSet.created_at.desc(), RuleSet.version_tag.desc())
                    .limit(limit)
                    .offset(offset)
                )
            )
            .scalars()
            .all()
        )
        return items, total

    async def _ensure_unique_version_tag(self, version_tag: str) -> None:
        existing = (
            await self.db.execute(select(RuleSet.id).where(RuleSet.version_tag == version_tag))
        ).scalar_one_or_none()
        if existing is not None:
            raise ApiError(
                status_code=409,
                code="RULE_VERSION_TAG_EXISTS",
                message=f"'{version_tag}' sürüm etiketi zaten kullanılıyor.",
            )

    async def create_draft(self, payload: RuleSetCreateRequest, *, admin_id: str) -> RuleSet:
        version_tag = payload.version_tag.strip()
        await self._ensure_unique_version_tag(version_tag)

        resolved_academic_year = payload.academic_year
        if payload.source_id is not None:
            source = await self.get_rule_set_or_404(payload.source_id)
            config = payload.config_json or RuleConfigV31.model_validate(source.config_json)
            if resolved_academic_year is None:
                resolved_academic_year = source.academic_year
        elif payload.config_json is not None:
            config = payload.config_json
            if resolved_academic_year is None:
                resolved_academic_year = "2026-2027"
        else:
            published = await self.get_published_rule_set()
            if published is None:
                raise ApiError(
                    status_code=400,
                    code="RULE_CONFIG_REQUIRED",
                    message="Taslak oluşturmak için source_id veya config_json gereklidir.",
                )
            config = RuleConfigV31.model_validate(published.config_json)
            if resolved_academic_year is None:
                resolved_academic_year = published.academic_year

        effective_from = payload.effective_from or date.today()
        effective_until = payload.effective_until
        if effective_until is not None and effective_until < effective_from:
            raise ApiError(
                status_code=422,
                code="VALIDATION_ERROR",
                message="Bitiş tarihi başlangıç tarihinden önce olamaz.",
            )

        rs = RuleSet(
            id=str(uuid.uuid4()),
            version_tag=version_tag,
            academic_year=resolved_academic_year,
            config_json=config.model_dump(mode="json"),
            status="DRAFT",
            lock_version=1,
            effective_from=effective_from,
            effective_until=effective_until,
            created_by=admin_id,
            approved_by=None,
        )
        self.db.add(rs)
        await self.db.flush()
        await write_audit_log(
            self.db,
            admin_id=admin_id,
            action="rule_set.draft_created",
            entity_type="rule_sets",
            entity_id=rs.id,
            payload_summary={"version_tag": rs.version_tag, "source_id": payload.source_id},
        )
        await self.db.commit()
        await self.db.refresh(rs)
        return rs

    async def update_draft(
        self,
        rule_id: str,
        payload: RuleSetDraftPatchRequest,
        *,
        admin_id: str,
    ) -> RuleSet:
        rs = await self.get_rule_set_or_404(rule_id)
        if rs.status != "DRAFT":
            raise ApiError(
                status_code=409,
                code="RULE_NOT_DRAFT",
                message="Yayınlanmış veya arşivlenmiş kural sürümleri değiştirilemez; yeni taslak oluşturun.",
            )
        if rs.lock_version != payload.lock_version:
            raise ApiError(
                status_code=409,
                code="LOCK_VERSION_CONFLICT",
                message="Kural seti başka bir yönetici tarafından güncellendi.",
                details={"expected_lock_version": rs.lock_version, "received": payload.lock_version},
            )

        if payload.academic_year is not None:
            rs.academic_year = payload.academic_year
        if payload.effective_from is not None:
            rs.effective_from = payload.effective_from
        if "effective_until" in payload.model_fields_set:
            rs.effective_until = payload.effective_until

        if rs.effective_until is not None and rs.effective_until < rs.effective_from:
            raise ApiError(
                status_code=422,
                code="VALIDATION_ERROR",
                message="Bitiş tarihi başlangıç tarihinden önce olamaz.",
            )

        rs.config_json = payload.config_json.model_dump(mode="json")
        rs.lock_version += 1
        await self.db.flush()

        await write_audit_log(
            self.db,
            admin_id=admin_id,
            action="rule_set.draft_updated",
            entity_type="rule_sets",
            entity_id=rs.id,
            payload_summary={
                "version_tag": rs.version_tag,
                "lock_version": rs.lock_version,
                "override_count": len(payload.config_json.period_overrides),
            },
        )
        await self.db.commit()
        await self.db.refresh(rs)
        return rs

    async def delete_draft(self, rule_id: str, *, admin_id: str) -> None:
        rs = await self.get_rule_set_or_404(rule_id)
        if rs.status != "DRAFT":
            raise ApiError(
                status_code=409,
                code="RULE_NOT_DRAFT",
                message="Yayınlanmış veya arşivlenmiş kural sürümleri silinemez.",
            )
        version_tag = rs.version_tag
        await self.db.delete(rs)
        await write_audit_log(
            self.db,
            admin_id=admin_id,
            action="rule_set.draft_deleted",
            entity_type="rule_sets",
            entity_id=rule_id,
            payload_summary={"version_tag": version_tag},
        )
        await self.db.commit()

    async def simulate(self, rule_id: str) -> SimulateDiffResponse:
        target = await self.get_rule_set_or_404(rule_id)
        baseline = await self.get_published_rule_set() or target
        baseline_cfg = RuleConfigV31.model_validate(baseline.config_json)
        draft_cfg = RuleConfigV31.model_validate(target.config_json)
        return simulate_config_diff(
            baseline_config=baseline_cfg,
            draft_config=draft_cfg,
            baseline_rule_set_id=baseline.id,
            draft_rule_set_id=target.id,
        )

    async def publish_draft(
        self,
        rule_id: str,
        payload: RuleSetPublishRequest,
        *,
        admin_id: str,
    ) -> RuleSet:
        rs = await self.get_rule_set_or_404(rule_id)
        if rs.status != "DRAFT":
            raise ApiError(
                status_code=409,
                code="RULE_NOT_DRAFT",
                message="Yalnızca taslak (DRAFT) durumundaki sürümler yayınlanabilir.",
            )

        if payload.lock_version is not None and rs.lock_version != payload.lock_version:
            raise ApiError(
                status_code=409,
                code="RULE_LOCK_CONFLICT",
                message="Taslak başka bir yönetici tarafından güncellendi; lütfen sayfayı yenileyip tekrar deneyin.",
                details={
                    "expected_lock_version": rs.lock_version,
                    "provided_lock_version": payload.lock_version,
                },
            )

        # Re-validate config invariants prior to publishing.
        RuleConfigV31.model_validate(rs.config_json)

        original_tag = rs.version_tag
        clean_tag = re.sub(r"-draft$", "", original_tag.strip(), flags=re.IGNORECASE).strip() or original_tag
        if clean_tag != original_tag:
            dup_stmt = select(RuleSet.id).where(
                RuleSet.version_tag == clean_tag,
                RuleSet.id != rs.id,
            )
            if (await self.db.execute(dup_stmt)).scalar_one_or_none() is not None:
                raise ApiError(
                    status_code=409,
                    code="RULE_VERSION_ALREADY_EXISTS",
                    message=f"'{clean_tag}' kural sürüm etiketi zaten mevcut.",
                    details={"version_tag": clean_tag},
                )

        prev = await self.get_published_rule_set()
        prev_id: str | None = None
        if prev is not None and prev.id != rs.id:
            prev_id = prev.id
            prev.status = "ARCHIVED"
            prev.effective_until = prev.effective_until or date.today()
            # Flush archive transition first so partial unique index on PUBLISHED stays valid.
            await self.db.flush()

        rs.version_tag = clean_tag
        rs.lock_version += 1
        rs.status = "PUBLISHED"
        rs.approved_by = payload.approved_by.strip()
        await self.db.flush()

        await write_audit_log(
            self.db,
            admin_id=admin_id,
            action="rule_set.published",
            entity_type="rule_sets",
            entity_id=rs.id,
            payload_summary={
                "version_tag": rs.version_tag,
                "original_version_tag": original_tag,
                "approved_by": rs.approved_by,
                "previous_published_id": prev_id,
            },
        )
        await self.db.commit()
        await self.db.refresh(rs)
        return rs

    async def _next_rollback_version_tag(self, base_tag: str) -> str:
        candidate = f"{base_tag}-rb"
        existing_tags = set(
            (await self.db.execute(select(RuleSet.version_tag))).scalars().all()
        )
        if candidate not in existing_tags:
            return candidate
        counter = 2
        while True:
            numbered = f"{base_tag}-rb-{counter}"
            if numbered not in existing_tags:
                return numbered
            counter += 1

    async def rollback_to_version(self, rule_id: str, *, admin_id: str) -> RuleSet:
        source = await self.get_rule_set_or_404(rule_id)
        if source.status == "DRAFT":
            raise ApiError(
                status_code=409,
                code="ROLLBACK_SOURCE_INVALID",
                message="Taslak sürüme rollback yapılamaz; yayınlanmış veya arşivlenmiş bir sürüm seçin.",
            )

        RuleConfigV31.model_validate(source.config_json)
        new_tag = await self._next_rollback_version_tag(source.version_tag)

        prev = await self.get_published_rule_set()
        prev_id: str | None = None
        if prev is not None:
            prev_id = prev.id
            prev.status = "ARCHIVED"
            prev.effective_until = prev.effective_until or date.today()
            await self.db.flush()

        new_rs = RuleSet(
            id=str(uuid.uuid4()),
            version_tag=new_tag,
            academic_year=source.academic_year,
            config_json=copy.deepcopy(source.config_json),
            status="PUBLISHED",
            lock_version=1,
            effective_from=date.today(),
            effective_until=None,
            created_by=admin_id,
            approved_by=f"Rollback ({source.version_tag})",
        )
        self.db.add(new_rs)
        await self.db.flush()

        await write_audit_log(
            self.db,
            admin_id=admin_id,
            action="rule_set.rolled_back",
            entity_type="rule_sets",
            entity_id=new_rs.id,
            payload_summary={
                "source_rule_set_id": source.id,
                "source_version_tag": source.version_tag,
                "new_version_tag": new_rs.version_tag,
                "previous_published_id": prev_id,
            },
        )
        await self.db.commit()
        await self.db.refresh(new_rs)
        return new_rs


class CourseAliasService:
    """CRUD service for İSG 1 / İSG 2 transcript course aliases."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_aliases(
        self,
        *,
        course_type: CourseType | None = None,
        include_inactive: bool = False,
    ) -> list[CourseAlias]:
        stmt = select(CourseAlias)
        if course_type is not None:
            stmt = stmt.where(CourseAlias.course_type == course_type)
        if not include_inactive:
            stmt = stmt.where(CourseAlias.is_active.is_(True))
        stmt = stmt.order_by(CourseAlias.course_type.asc(), CourseAlias.course_code.asc())
        return list((await self.db.execute(stmt)).scalars().all())

    async def get_alias_or_404(self, alias_id: str) -> CourseAlias:
        alias = await self.db.get(CourseAlias, alias_id)
        if alias is None:
            raise ApiError(
                status_code=404,
                code="COURSE_ALIAS_NOT_FOUND",
                message="Ders kodu takma adı bulunamadı.",
            )
        return alias

    async def _ensure_unique_pair(
        self,
        course_type: str,
        course_code: str,
        *,
        exclude_id: str | None = None,
    ) -> None:
        stmt = select(CourseAlias).where(
            CourseAlias.course_type == course_type,
            CourseAlias.course_code == course_code,
        )
        existing = (await self.db.execute(stmt)).scalar_one_or_none()
        if existing is not None and existing.id != exclude_id:
            raise ApiError(
                status_code=409,
                code="COURSE_ALIAS_ALREADY_EXISTS",
                message=f"{course_type} için '{course_code}' ders kodu zaten kayıtlı.",
            )

    async def create_alias(
        self,
        payload: CourseAliasCreateRequest,
        *,
        admin_id: str,
    ) -> CourseAlias:
        normalized_code = payload.course_code.strip().upper()
        normalized_name = payload.course_name_alias.strip()
        await self._ensure_unique_pair(payload.course_type, normalized_code)

        alias = CourseAlias(
            id=str(uuid.uuid4()),
            course_type=payload.course_type,
            course_code=normalized_code,
            course_name_alias=normalized_name,
            is_active=payload.is_active,
            updated_by=admin_id,
        )
        self.db.add(alias)
        await self.db.flush()
        await write_audit_log(
            self.db,
            admin_id=admin_id,
            action="course_alias.created",
            entity_type="course_aliases",
            entity_id=alias.id,
            payload_summary={
                "course_type": alias.course_type,
                "course_code": alias.course_code,
            },
        )
        await self.db.commit()
        await self.db.refresh(alias)
        return alias

    async def update_alias(
        self,
        alias_id: str,
        payload: CourseAliasPatchRequest,
        *,
        admin_id: str,
    ) -> CourseAlias:
        alias = await self.get_alias_or_404(alias_id)
        new_type = payload.course_type if payload.course_type is not None else alias.course_type
        new_code = (
            payload.course_code.strip().upper()
            if payload.course_code is not None
            else alias.course_code
        )
        await self._ensure_unique_pair(new_type, new_code, exclude_id=alias.id)

        alias.course_type = new_type
        alias.course_code = new_code
        if payload.course_name_alias is not None:
            alias.course_name_alias = payload.course_name_alias.strip()
        if payload.is_active is not None:
            alias.is_active = payload.is_active
        alias.updated_by = admin_id
        await self.db.flush()

        await write_audit_log(
            self.db,
            admin_id=admin_id,
            action="course_alias.updated",
            entity_type="course_aliases",
            entity_id=alias.id,
            payload_summary={
                "course_type": alias.course_type,
                "course_code": alias.course_code,
                "is_active": alias.is_active,
            },
        )
        await self.db.commit()
        await self.db.refresh(alias)
        return alias

    async def delete_alias(self, alias_id: str, *, admin_id: str) -> None:
        alias = await self.get_alias_or_404(alias_id)
        summary = {"course_type": alias.course_type, "course_code": alias.course_code}
        await self.db.delete(alias)
        await write_audit_log(
            self.db,
            admin_id=admin_id,
            action="course_alias.deleted",
            entity_type="course_aliases",
            entity_id=alias_id,
            payload_summary=summary,
        )
        await self.db.commit()
