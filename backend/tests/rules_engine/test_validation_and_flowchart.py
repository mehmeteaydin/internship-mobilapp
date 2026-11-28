from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.modules.rules_engine.flowchart import compile_flowchart
from app.modules.rules_engine.schemas import RuleConfigV31

REPO_ROOT = Path(__file__).resolve().parents[3]


def _load_fixture_config() -> dict:
    fixture_path = REPO_ROOT / "assets" / "mock_data" / "active_rule_set_v3_1.json"
    raw = json.loads(fixture_path.read_text(encoding="utf-8"))
    return raw["config_json"]


def test_active_rule_set_fixture_validates_and_serializes_cleanly() -> None:
    cfg = RuleConfigV31.model_validate(_load_fixture_config())
    assert cfg.schema_version == "3.1"
    assert len(cfg.period_overrides) == 1
    dumped = cfg.model_dump(mode="json")
    assert dumped["period_overrides"][0]["effective_from"] == "2026-11-24"


def test_rule_config_rejects_hard_constraints_duplicates_and_overlaps() -> None:
    # 1) Y1_SEM cannot be allowed in limits
    bad_limits = _load_fixture_config()
    bad_limits["limits"]["first_year_semester_allowed"] = True
    with pytest.raises(ValidationError):
        RuleConfigV31.model_validate(bad_limits)

    # 2) Y1_SEM cannot be overridden to ELIGIBLE
    bad_y1_ov = _load_fixture_config()
    bad_y1_ov["period_overrides"] = [
        {
            "override_id": "bad-y1-sem",
            "profile_scope": "ALL",
            "academic_year_index": 1,
            "period_type": "SEM",
            "status": "ELIGIBLE",
            "reason": "Y1_SEM açma denemesi",
            "effective_from": "2026-11-24",
            "effective_until": None,
            "source_reference": "Karar",
        }
    ]
    with pytest.raises(ValidationError):
        RuleConfigV31.model_validate(bad_y1_ov)

    # 3) CONDITIONAL_ELIGIBLE cannot be assigned as an override status
    bad_status_ov = _load_fixture_config()
    bad_status_ov["period_overrides"][0]["status"] = "CONDITIONAL_ELIGIBLE"
    with pytest.raises(ValidationError):
        RuleConfigV31.model_validate(bad_status_ov)

    # 4) effective_until before effective_from rejected
    bad_dates = _load_fixture_config()
    bad_dates["period_overrides"][0]["effective_from"] = "2026-12-10"
    bad_dates["period_overrides"][0]["effective_until"] = "2026-12-01"
    with pytest.raises(ValidationError):
        RuleConfigV31.model_validate(bad_dates)

    # 5) Duplicate override_id rejected
    dup_id = _load_fixture_config()
    dup_id["period_overrides"].append(
        {
            "override_id": "committee-decision-2026-001",
            "profile_scope": "ISG2",
            "academic_year_index": 4,
            "period_type": "SEM",
            "status": "NOT_ELIGIBLE",
            "reason": "Çift ID testi",
            "effective_from": "2026-11-24",
            "effective_until": None,
            "source_reference": "Karar",
        }
    )
    with pytest.raises(ValidationError):
        RuleConfigV31.model_validate(dup_id)

    # 6) Overlapping effective date ranges for same (profile_scope, academic_year_index, period_type) rejected
    overlap = _load_fixture_config()
    overlap["period_overrides"] = [
        {
            "override_id": "ov-a",
            "profile_scope": "ISG1",
            "academic_year_index": 2,
            "period_type": "SUM",
            "status": "REVIEW_REQUIRED",
            "reason": "İlk aralık",
            "effective_from": "2026-11-01",
            "effective_until": "2026-12-31",
            "source_reference": "Karar A",
        },
        {
            "override_id": "ov-b",
            "profile_scope": "ISG1",
            "academic_year_index": 2,
            "period_type": "SUM",
            "status": "NOT_ELIGIBLE",
            "reason": "Çakışan aralık",
            "effective_from": "2026-12-15",
            "effective_until": "2027-01-15",
            "source_reference": "Karar B",
        },
    ]
    with pytest.raises(ValidationError):
        RuleConfigV31.model_validate(overlap)


def test_rule_config_accepts_non_overlapping_and_different_scope_overrides() -> None:
    valid = _load_fixture_config()
    valid["period_overrides"] = [
        {
            "override_id": "ov-seq-1",
            "profile_scope": "ISG1",
            "academic_year_index": 2,
            "period_type": "SUM",
            "status": "REVIEW_REQUIRED",
            "reason": "İlk dönem",
            "effective_from": "2026-11-01",
            "effective_until": "2026-11-30",
            "source_reference": "Karar 1",
        },
        {
            "override_id": "ov-seq-2",
            "profile_scope": "ISG1",
            "academic_year_index": 2,
            "period_type": "SUM",
            "status": "ELIGIBLE",
            "reason": "Sonraki dönem",
            "effective_from": "2026-12-01",
            "effective_until": "2026-12-31",
            "source_reference": "Karar 2",
        },
        {
            "override_id": "ov-scope-all",
            "profile_scope": "ALL",
            "academic_year_index": 2,
            "period_type": "SUM",
            "status": "NOT_ELIGIBLE",
            "reason": "Farklı kapsam",
            "effective_from": "2026-11-01",
            "effective_until": None,
            "source_reference": "Karar 3",
        },
        {
            "override_id": "ov-y1-sem-deny",
            "profile_scope": "ALL",
            "academic_year_index": 1,
            "period_type": "SEM",
            "status": "NOT_ELIGIBLE",
            "reason": "Y1_SEM yasağı teyidi",
            "effective_from": "2026-11-01",
            "effective_until": None,
            "source_reference": "Karar 4",
        },
    ]
    cfg = RuleConfigV31.model_validate(valid)
    assert len(cfg.period_overrides) == 4


def test_compile_flowchart_outputs_react_flow_graph_and_mermaid() -> None:
    cfg = RuleConfigV31.model_validate(_load_fixture_config())
    graph = compile_flowchart(cfg, rule_set_id="rs-1", version_tag="v3.1.0")
    assert graph.rule_set_id == "rs-1"
    assert graph.version_tag == "v3.1.0"
    assert len(graph.nodes) == 13
    assert len(graph.edges) == 14
    node_ids = {n.id for n in graph.nodes}
    assert {"start", "q_isg2", "p_isg2", "q_isg1", "ov", "out"}.issubset(node_ids)
    assert graph.mermaid.startswith("flowchart TD")
    assert "ISG1 Y2_SUM -> REVIEW_REQUIRED" in graph.mermaid
    assert "Cumartesi=Kapalı" in next(n.data["label"] for n in graph.nodes if n.id == "out")
