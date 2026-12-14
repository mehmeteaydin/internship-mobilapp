from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.admin_auth.dependencies import get_current_admin
from app.modules.admin_auth.models import AdminUser
from app.modules.rules_engine.schemas import (
    ActiveRuleSetResponse,
    CourseAliasCreateRequest,
    CourseAliasPatchRequest,
    CourseAliasResponse,
    CourseType,
    FlowchartResponse,
    RuleSetCreateRequest,
    RuleSetDraftPatchRequest,
    RuleSetPublishRequest,
    RuleSetRecordResponse,
    RuleStatus,
    SimulateDiffResponse,
)
from app.modules.rules_engine.service import CourseAliasService, RulesEngineService

public_router = APIRouter(prefix="/api/v1/rules", tags=["rules"])
admin_rules_router = APIRouter(prefix="/api/v1/admin/rules", tags=["admin-rules"])
admin_aliases_router = APIRouter(
    prefix="/api/v1/admin/course-aliases",
    tags=["admin-course-aliases"],
)

router = APIRouter()


@public_router.get("/active", response_model=ActiveRuleSetResponse)
async def get_active_rules(
    db: AsyncSession = Depends(get_db),
) -> ActiveRuleSetResponse:
    service = RulesEngineService(db)
    published = await service.get_published_or_404()
    return service.build_active_response(published)


@public_router.get("/active/flowchart", response_model=FlowchartResponse)
async def get_active_flowchart(
    db: AsyncSession = Depends(get_db),
) -> FlowchartResponse:
    service = RulesEngineService(db)
    return await service.build_active_flowchart()


@admin_rules_router.get("", response_model=list[RuleSetRecordResponse])
async def list_rule_sets(
    response: Response,
    status_filter: RuleStatus | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    _: AdminUser = Depends(get_current_admin),
) -> list[RuleSetRecordResponse]:
    service = RulesEngineService(db)
    items, total = await service.list_rule_sets(
        status_filter=status_filter,
        limit=limit,
        offset=offset,
    )
    response.headers["X-Total-Count"] = str(total)
    return [RuleSetRecordResponse.model_validate(item) for item in items]


@admin_rules_router.post("", response_model=RuleSetRecordResponse, status_code=status.HTTP_201_CREATED)
async def create_rule_draft(
    payload: RuleSetCreateRequest,
    db: AsyncSession = Depends(get_db),
    admin: AdminUser = Depends(get_current_admin),
) -> RuleSetRecordResponse:
    service = RulesEngineService(db)
    created = await service.create_draft(payload, admin_id=admin.email)
    return RuleSetRecordResponse.model_validate(created)


@admin_rules_router.get("/{rule_id}", response_model=RuleSetRecordResponse)
async def get_rule_set_detail(
    rule_id: str,
    db: AsyncSession = Depends(get_db),
    _: AdminUser = Depends(get_current_admin),
) -> RuleSetRecordResponse:
    service = RulesEngineService(db)
    rs = await service.get_rule_set_or_404(rule_id)
    return RuleSetRecordResponse.model_validate(rs)


@admin_rules_router.patch("/{rule_id}", response_model=RuleSetRecordResponse)
async def update_rule_draft(
    rule_id: str,
    payload: RuleSetDraftPatchRequest,
    db: AsyncSession = Depends(get_db),
    admin: AdminUser = Depends(get_current_admin),
) -> RuleSetRecordResponse:
    service = RulesEngineService(db)
    updated = await service.update_draft(rule_id, payload, admin_id=admin.email)
    return RuleSetRecordResponse.model_validate(updated)


@admin_rules_router.delete("/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_rule_draft(
    rule_id: str,
    db: AsyncSession = Depends(get_db),
    admin: AdminUser = Depends(get_current_admin),
) -> Response:
    service = RulesEngineService(db)
    await service.delete_draft(rule_id, admin_id=admin.email)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@admin_rules_router.post("/{rule_id}/simulate", response_model=SimulateDiffResponse)
async def simulate_rule_set(
    rule_id: str,
    db: AsyncSession = Depends(get_db),
    _: AdminUser = Depends(get_current_admin),
) -> SimulateDiffResponse:
    service = RulesEngineService(db)
    return await service.simulate(rule_id)


@admin_rules_router.post("/{rule_id}/publish", response_model=RuleSetRecordResponse)
async def publish_rule_set(
    rule_id: str,
    payload: RuleSetPublishRequest,
    db: AsyncSession = Depends(get_db),
    admin: AdminUser = Depends(get_current_admin),
) -> RuleSetRecordResponse:
    service = RulesEngineService(db)
    published = await service.publish_draft(rule_id, payload, admin_id=admin.email)
    return RuleSetRecordResponse.model_validate(published)


@admin_rules_router.post(
    "/{rule_id}/rollback",
    response_model=RuleSetRecordResponse,
    status_code=status.HTTP_201_CREATED,
)
async def rollback_rule_set(
    rule_id: str,
    db: AsyncSession = Depends(get_db),
    admin: AdminUser = Depends(get_current_admin),
) -> RuleSetRecordResponse:
    service = RulesEngineService(db)
    rolled_back = await service.rollback_to_version(rule_id, admin_id=admin.email)
    return RuleSetRecordResponse.model_validate(rolled_back)


@admin_aliases_router.get("", response_model=list[CourseAliasResponse])
async def list_course_aliases(
    course_type: CourseType | None = None,
    include_inactive: bool = False,
    db: AsyncSession = Depends(get_db),
    _: AdminUser = Depends(get_current_admin),
) -> list[CourseAliasResponse]:
    service = CourseAliasService(db)
    items = await service.list_aliases(
        course_type=course_type,
        include_inactive=include_inactive,
    )
    return [CourseAliasResponse.model_validate(item) for item in items]


@admin_aliases_router.post(
    "",
    response_model=CourseAliasResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_course_alias(
    payload: CourseAliasCreateRequest,
    db: AsyncSession = Depends(get_db),
    admin: AdminUser = Depends(get_current_admin),
) -> CourseAliasResponse:
    service = CourseAliasService(db)
    created = await service.create_alias(payload, admin_id=admin.email)
    return CourseAliasResponse.model_validate(created)


@admin_aliases_router.get("/{alias_id}", response_model=CourseAliasResponse)
async def get_course_alias_detail(
    alias_id: str,
    db: AsyncSession = Depends(get_db),
    _: AdminUser = Depends(get_current_admin),
) -> CourseAliasResponse:
    service = CourseAliasService(db)
    item = await service.get_alias_or_404(alias_id)
    return CourseAliasResponse.model_validate(item)


@admin_aliases_router.patch("/{alias_id}", response_model=CourseAliasResponse)
async def update_course_alias(
    alias_id: str,
    payload: CourseAliasPatchRequest,
    db: AsyncSession = Depends(get_db),
    admin: AdminUser = Depends(get_current_admin),
) -> CourseAliasResponse:
    service = CourseAliasService(db)
    updated = await service.update_alias(alias_id, payload, admin_id=admin.email)
    return CourseAliasResponse.model_validate(updated)


@admin_aliases_router.delete("/{alias_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_course_alias(
    alias_id: str,
    db: AsyncSession = Depends(get_db),
    admin: AdminUser = Depends(get_current_admin),
) -> Response:
    service = CourseAliasService(db)
    await service.delete_alias(alias_id, admin_id=admin.email)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


router.include_router(public_router)
router.include_router(admin_rules_router)
router.include_router(admin_aliases_router)
