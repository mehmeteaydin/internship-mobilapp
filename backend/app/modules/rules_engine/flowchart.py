from __future__ import annotations

from typing import Any

from app.modules.rules_engine.schemas import (
    FlowchartEdge,
    FlowchartNode,
    FlowchartResponse,
    RuleConfigV31,
)

_NODE_STYLES: dict[str, dict[str, Any]] = {
    "info": {
        "background": "#dbeafe",
        "border": "2px solid #2563eb",
        "color": "#1e40af",
        "borderRadius": "10px",
        "padding": "10px 14px",
        "fontSize": "12px",
        "fontWeight": 600,
    },
    "success": {
        "background": "#dcfce7",
        "border": "2px solid #16a34a",
        "color": "#166534",
        "borderRadius": "10px",
        "padding": "10px 14px",
        "fontSize": "12px",
        "fontWeight": 600,
    },
    "warning": {
        "background": "#fef3c7",
        "border": "2px solid #d97706",
        "color": "#92400e",
        "borderRadius": "10px",
        "padding": "10px 14px",
        "fontSize": "12px",
        "fontWeight": 600,
    },
    "danger": {
        "background": "#fde8e8",
        "border": "2px solid #dc2626",
        "color": "#991b1b",
        "borderRadius": "10px",
        "padding": "10px 14px",
        "fontSize": "12px",
        "fontWeight": 600,
    },
}


def compile_flowchart(
    config: RuleConfigV31,
    *,
    rule_set_id: str | None = None,
    version_tag: str | None = None,
) -> FlowchartResponse:
    """Compile a RuleConfigV31 into React Flow nodes/edges and Mermaid flowchart syntax."""
    validity_years = config.global_toggles.isg1_validity_academic_years
    sem_max = config.limits.semester_max_count
    sum_max = config.limits.summer_max_count
    y1_sum_max = config.limits.first_year_summer_max_count
    overrides = config.period_overrides

    if overrides:
        ov_summary = ", ".join(
            f"{o.profile_scope} Y{o.academic_year_index}_{o.period_type}->{o.status}"
            for o in overrides
        )
        override_label = f"Aktif dönem istisnaları ({len(overrides)} adet): {ov_summary}"
        mermaid_overrides = "; ".join(
            f"{o.profile_scope} Y{o.academic_year_index}_{o.period_type} -> {o.status}"
            for o in overrides
        )
    else:
        override_label = "Aktif dönem istisnaları: Yok"
        mermaid_overrides = "Yok"

    saturday_label = "Açık" if config.global_toggles.allow_saturday_workday else "Kapalı"
    half_day_label = (
        "1 Gün" if config.global_toggles.count_half_day_public_holidays_as_full_workday else "0.5"
    )

    nodes = [
        FlowchartNode(
            id="start",
            position={"x": 260, "y": 10},
            data={"label": f"Transkript & Öğrenci Onayı ({config.title})"},
            style={**_NODE_STYLES["info"], "width": 280},
        ),
        FlowchartNode(
            id="q_isg2",
            position={"x": 260, "y": 100},
            data={"label": "İSG 2 Kesin Başarılı mı? (AA–CC, G)"},
            style={**_NODE_STYLES["info"], "width": 280},
        ),
        FlowchartNode(
            id="p_isg2",
            position={"x": 610, "y": 100},
            data={"label": f"UYGUN (İSG 2): Geçiş sonrası süresiz (Sömestr en fazla {sem_max} | Yaz en fazla {sum_max})"},
            style={**_NODE_STYLES["success"], "width": 280},
        ),
        FlowchartNode(
            id="q_isg1",
            position={"x": 260, "y": 205},
            data={"label": f"İSG 1 Kesin Başarılı mı? ({validity_years} Yıl Pencere)"},
            style={**_NODE_STYLES["info"], "width": 280},
        ),
        FlowchartNode(
            id="r_y1f",
            position={"x": 20, "y": 325},
            data={
                "label": f"1. sınıfta geçti: 1. Sınıf Sömestr YASAK | 1. Sınıf Yaz {y1_sum_max} | 2. Sınıf Sömestr {sem_max} | 2. Sınıf Yaz {sum_max}"
            },
            style={**_NODE_STYLES["warning"], "width": 240},
        ),
        FlowchartNode(
            id="r_nf",
            position={"x": 280, "y": 325},
            data={
                "label": f"2. sınıf ve sonrası: geçtiği yıl + {validity_years - 1} yıl (Sömestr en fazla {sem_max} | Yaz en fazla {sum_max})"
            },
            style={**_NODE_STYLES["success"], "width": 255},
        ),
        FlowchartNode(
            id="q_cond",
            position={"x": 580, "y": 230},
            data={"label": "Devam Ediyor + Simülasyon Seçti mi?"},
            style={**_NODE_STYLES["info"], "width": 260},
        ),
        FlowchartNode(
            id="r_cond",
            position={"x": 880, "y": 230},
            data={"label": "KOŞULLU UYGUN (Belge Üretilemez)"},
            style={**_NODE_STYLES["warning"], "width": 250},
        ),
        FlowchartNode(
            id="q_rev",
            position={"x": 580, "y": 335},
            data={"label": "DC/DD, Belirsiz MU veya Sadece Stajı Kalan mı?"},
            style={**_NODE_STYLES["info"], "width": 260},
        ),
        FlowchartNode(
            id="r_rev",
            position={"x": 880, "y": 335},
            data={"label": "KOMİSYON İNCELEMESİ"},
            style={**_NODE_STYLES["warning"], "width": 250},
        ),
        FlowchartNode(
            id="r_no",
            position={"x": 580, "y": 445},
            data={"label": "UYGUN DEĞİL (Tüm Dönemler Kapalı)"},
            style={**_NODE_STYLES["danger"], "width": 260},
        ),
        FlowchartNode(
            id="ov",
            position={"x": 180, "y": 455},
            data={"label": override_label},
            style={**(_NODE_STYLES["warning"] if overrides else _NODE_STYLES["info"]), "width": 340},
        ),
        FlowchartNode(
            id="out",
            position={"x": 220, "y": 565},
            data={"label": f"Karar Çıktısı (Cumartesi={saturday_label}, YarımGün={half_day_label})"},
            style={**_NODE_STYLES["success"], "width": 360},
        ),
    ]

    edges = [
        FlowchartEdge(id="e-start-isg2", source="start", target="q_isg2", animated=True),
        FlowchartEdge(id="e-isg2-yes", source="q_isg2", target="p_isg2", label="Evet"),
        FlowchartEdge(id="e-isg2-no", source="q_isg2", target="q_isg1", label="Hayır"),
        FlowchartEdge(id="e-isg1-y1", source="q_isg1", target="r_y1f", label="1. sınıf"),
        FlowchartEdge(id="e-isg1-nf", source="q_isg1", target="r_nf", label="2. sınıf ve sonrası"),
        FlowchartEdge(id="e-isg1-no", source="q_isg1", target="q_cond", label="Hayır"),
        FlowchartEdge(id="e-cond-yes", source="q_cond", target="r_cond", label="Evet"),
        FlowchartEdge(id="e-cond-no", source="q_cond", target="q_rev", label="Hayır"),
        FlowchartEdge(id="e-rev-yes", source="q_rev", target="r_rev", label="Evet"),
        FlowchartEdge(id="e-rev-no", source="q_rev", target="r_no", label="Hayır"),
        FlowchartEdge(id="e-p2-ov", source="p_isg2", target="ov"),
        FlowchartEdge(id="e-y1-ov", source="r_y1f", target="ov"),
        FlowchartEdge(id="e-nf-ov", source="r_nf", target="ov"),
        FlowchartEdge(id="e-ov-out", source="ov", target="out", animated=True),
    ]

    mermaid = "\n".join(
        [
            "flowchart TD",
            f'    Start(["{config.title} (v{config.schema_version})"]) --> Q_ISG2{{"İSG 2 Kesin Başarılı mı?"}}',
            f'    Q_ISG2 -- "Evet" --> P_ISG2["UYGUN: Süresiz (Sömestr en fazla {sem_max} / Yaz en fazla {sum_max})"]',
            f'    Q_ISG2 -- "Hayır" --> Q_ISG1{{"İSG 1 Kesin Başarılı mı? ({validity_years} yıl)"}}',
            f'    Q_ISG1 -- "N=1" --> R_Y1["Y1_SEM: YASAK | Y1_SUM: Max {y1_sum_max} | Y2_SUM: Max {sum_max}"]',
            f'    Q_ISG1 -- "N>=2" --> R_NF["N..N+{validity_years - 1} Penceresi (SEM {sem_max} / SUM {sum_max})"]',
            '    Q_ISG1 -- "Hayır" --> Q_Cond{"Devam Ediyor + Simülasyon?"}',
            '    Q_Cond -- "Evet" --> R_Cond["CONDITIONAL_ELIGIBLE (Belge Yok)"]',
            '    Q_Cond -- "Hayır" --> Q_Rev{"DC/DD veya Belirsiz MU?"}',
            '    Q_Rev -- "Evet" --> R_Rev["REVIEW_REQUIRED (Komisyon)"]',
            f'    Q_Rev -- "Hayır" --> R_No["{config.undefined_period_policy} (Tüm Dönemler Kapalı)"]',
            f'    P_ISG2 --> Ov{{"period_overrides: {mermaid_overrides}"}}',
            "    R_Y1 --> Ov",
            "    R_NF --> Ov",
            '    Ov --> Out(["Kesin Dönem Raporu"])',
            "    classDef danger fill:#fde8e8,stroke:#dc2626,color:#991b1b",
            "    classDef warning fill:#fef3c7,stroke:#d97706,color:#92400e",
            "    classDef success fill:#dcfce7,stroke:#16a34a,color:#166534",
            "    classDef info fill:#dbeafe,stroke:#2563eb,color:#1e40af",
            "    class R_No danger",
            "    class R_Y1,R_Cond,R_Rev warning",
            "    class P_ISG2,R_NF success",
            "    class Q_ISG2,Q_ISG1,Q_Cond,Q_Rev,Ov info",
        ]
    )

    return FlowchartResponse(
        rule_set_id=rule_set_id,
        version_tag=version_tag,
        nodes=nodes,
        edges=edges,
        mermaid=mermaid,
    )
