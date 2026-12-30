import { periodLabel, statusLabel } from "@/lib/labels";
import type { Edge, Node } from "@xyflow/react";
import type { RuleConfigV31 } from "../rule-matrix/schema";

export interface FlowchartGraphResult {
  nodes: Node[];
  edges: Edge[];
}

const NODE_STYLES = {
  info: {
    background: "#dbeafe",
    border: "2px solid #2563eb",
    color: "#1e40af",
    borderRadius: "10px",
    padding: "10px 14px",
    fontSize: "12px",
    fontWeight: 600,
  },
  success: {
    background: "#dcfce7",
    border: "2px solid #16a34a",
    color: "#166534",
    borderRadius: "10px",
    padding: "10px 14px",
    fontSize: "12px",
    fontWeight: 600,
  },
  warning: {
    background: "#fef3c7",
    border: "2px solid #d97706",
    color: "#92400e",
    borderRadius: "10px",
    padding: "10px 14px",
    fontSize: "12px",
    fontWeight: 600,
  },
  danger: {
    background: "#fde8e8",
    border: "2px solid #dc2626",
    color: "#991b1b",
    borderRadius: "10px",
    padding: "10px 14px",
    fontSize: "12px",
    fontWeight: 600,
  },
} as const;

export function matrixToGraph(config: RuleConfigV31): FlowchartGraphResult {
  const validityYears = config.global_toggles.isg1_validity_academic_years;
  const semMax = config.limits.semester_max_count;
  const sumMax = config.limits.summer_max_count;
  const y1SumMax = config.limits.first_year_summer_max_count;
  const overrideCount = config.period_overrides.length;

  const hasOverrides = overrideCount > 0;
  const overrideLabel = hasOverrides
    ? `Aktif dönem istisnaları (${overrideCount} adet): ${config.period_overrides
        .map((o) => `${periodLabel(`Y${o.academic_year_index}_${o.period_type}`)}: ${statusLabel(o.status)}`)
        .join(", ")}`
    : "Aktif dönem istisnaları: Yok";

  const nodes: Node[] = [
    {
      id: "start",
      position: { x: 260, y: 10 },
      data: { label: `Transkript & Öğrenci Onayı (${config.title})` },
      style: { ...NODE_STYLES.info, width: 280 },
    },
    {
      id: "q_isg2",
      position: { x: 260, y: 100 },
      data: { label: "İSG 2 Kesin Başarılı mı? (AA–CC, G)" },
      style: { ...NODE_STYLES.info, width: 280 },
    },
    {
      id: "p_isg2",
      position: { x: 610, y: 100 },
      data: {
        label: `UYGUN (İSG 2): Geçiş sonrası süresiz (Sömestr en fazla ${semMax} | Yaz en fazla ${sumMax})`,
      },
      style: { ...NODE_STYLES.success, width: 280 },
    },
    {
      id: "q_isg1",
      position: { x: 260, y: 205 },
      data: { label: `İSG 1 Kesin Başarılı mı? (${validityYears} Yıl Pencere)` },
      style: { ...NODE_STYLES.info, width: 280 },
    },
    {
      id: "r_y1f",
      position: { x: 20, y: 325 },
      data: {
        label: `1. sınıfta geçti: 1. Sınıf Sömestr YASAK | 1. Sınıf Yaz ${y1SumMax} | 2. Sınıf Sömestr ${semMax} | 2. Sınıf Yaz ${sumMax}`,
      },
      style: { ...NODE_STYLES.warning, width: 240 },
    },
    {
      id: "r_nf",
      position: { x: 280, y: 325 },
      data: {
        label: `2. sınıf ve sonrası: geçtiği yıl + ${validityYears - 1} yıl (Sömestr en fazla ${semMax} | Yaz en fazla ${sumMax})`,
      },
      style: { ...NODE_STYLES.success, width: 255 },
    },
    {
      id: "q_cond",
      position: { x: 580, y: 230 },
      data: { label: "Devam Ediyor + Simülasyon Seçti mi?" },
      style: { ...NODE_STYLES.info, width: 260 },
    },
    {
      id: "r_cond",
      position: { x: 880, y: 230 },
      data: { label: "KOŞULLU UYGUN (Belge Üretilemez)" },
      style: { ...NODE_STYLES.warning, width: 250 },
    },
    {
      id: "q_rev",
      position: { x: 580, y: 335 },
      data: { label: "DC/DD, Belirsiz MU veya Sadece Stajı Kalan mı?" },
      style: { ...NODE_STYLES.info, width: 260 },
    },
    {
      id: "r_rev",
      position: { x: 880, y: 335 },
      data: { label: "KOMİSYON İNCELEMESİ" },
      style: { ...NODE_STYLES.warning, width: 250 },
    },
    {
      id: "r_no",
      position: { x: 580, y: 445 },
      data: { label: "UYGUN DEĞİL (Tüm Dönemler Kapalı)" },
      style: { ...NODE_STYLES.danger, width: 260 },
    },
    {
      id: "ov",
      position: { x: 180, y: 455 },
      data: { label: overrideLabel },
      style: {
        ...(hasOverrides ? NODE_STYLES.warning : NODE_STYLES.info),
        width: 340,
      },
    },
    {
      id: "out",
      position: { x: 220, y: 565 },
      data: {
        label: `Karar Çıktısı (Cumartesi=${config.global_toggles.allow_saturday_workday ? "Açık" : "Kapalı"}, YarımGün=${config.global_toggles.count_half_day_public_holidays_as_full_workday ? "1 Gün" : "0.5"})`,
      },
      style: { ...NODE_STYLES.success, width: 360 },
    },
  ];

  const edges: Edge[] = [
    { id: "e-start-isg2", source: "start", target: "q_isg2", animated: true },
    { id: "e-isg2-yes", source: "q_isg2", target: "p_isg2", label: "Evet" },
    { id: "e-isg2-no", source: "q_isg2", target: "q_isg1", label: "Hayır" },
    { id: "e-isg1-y1", source: "q_isg1", target: "r_y1f", label: "1. sınıf" },
    { id: "e-isg1-nf", source: "q_isg1", target: "r_nf", label: "2. sınıf ve sonrası" },
    { id: "e-isg1-no", source: "q_isg1", target: "q_cond", label: "Hayır" },
    { id: "e-cond-yes", source: "q_cond", target: "r_cond", label: "Evet" },
    { id: "e-cond-no", source: "q_cond", target: "q_rev", label: "Hayır" },
    { id: "e-rev-yes", source: "q_rev", target: "r_rev", label: "Evet" },
    { id: "e-rev-no", source: "q_rev", target: "r_no", label: "Hayır" },
    { id: "e-p2-ov", source: "p_isg2", target: "ov" },
    { id: "e-y1-ov", source: "r_y1f", target: "ov" },
    { id: "e-nf-ov", source: "r_nf", target: "ov" },
    { id: "e-ov-out", source: "ov", target: "out", animated: true },
  ];

  return { nodes, edges };
}

export function configToMermaid(config: RuleConfigV31): string {
  const validity = config.global_toggles.isg1_validity_academic_years;
  const semMax = config.limits.semester_max_count;
  const sumMax = config.limits.summer_max_count;
  const y1Sum = config.limits.first_year_summer_max_count;
  const overrideNodes =
    config.period_overrides.length > 0
      ? config.period_overrides
          .map(
            (o) =>
              `${o.profile_scope} Y${o.academic_year_index}_${o.period_type} -> ${o.status}`
          )
          .join("; ")
      : "Yok";

  return [
    "flowchart TD",
    `    Start(["${config.title} (v${config.schema_version})"]) --> Q_ISG2{"İSG 2 Kesin Başarılı mı?"}`,
    `    Q_ISG2 -- "Evet" --> P_ISG2["UYGUN: Süresiz (Sömestr en fazla ${semMax} / Yaz en fazla ${sumMax})"]`,
    `    Q_ISG2 -- "Hayır" --> Q_ISG1{"İSG 1 Kesin Başarılı mı? (${validity} yıl)"}`,
    `    Q_ISG1 -- "N=1" --> R_Y1["Y1_SEM: YASAK | Y1_SUM: Max ${y1Sum} | Y2_SUM: Max ${sumMax}"]`,
    `    Q_ISG1 -- "N>=2" --> R_NF["N..N+${validity - 1} Penceresi (SEM ${semMax} / SUM ${sumMax})"]`,
    `    Q_ISG1 -- "Hayır" --> Q_Cond{"Devam Ediyor + Simülasyon?"}`,
    `    Q_Cond -- "Evet" --> R_Cond["CONDITIONAL_ELIGIBLE (Belge Yok)"]`,
    `    Q_Cond -- "Hayır" --> Q_Rev{"DC/DD veya Belirsiz MU?"}`,
    `    Q_Rev -- "Evet" --> R_Rev["REVIEW_REQUIRED (Komisyon)"]`,
    `    Q_Rev -- "Hayır" --> R_No["${config.undefined_period_policy} (Tüm Dönemler Kapalı)"]`,
    `    P_ISG2 --> Ov{"Dönem İstisnaları: ${overrideNodes}"}`,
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
  ].join("\n");
}

function escapeXml(raw: string): string {
  return raw
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&apos;");
}

function wrapLabelLines(text: string, maxChars = 34): string[] {
  const words = text.split(/\s+/).filter(Boolean);
  const lines: string[] = [];
  let current = "";
  for (const word of words) {
    if (!current) {
      current = word;
    } else if (current.length + 1 + word.length <= maxChars) {
      current += ` ${word}`;
    } else {
      lines.push(current);
      current = word;
    }
  }
  if (current) lines.push(current);
  return lines.length > 0 ? lines : [""];
}

export function graphToStandaloneSvg(
  nodes: Node[],
  edges: Edge[],
  title = "Staj Kuralları Flowchart"
): string {
  const nodeBoxes = nodes.map((node) => {
    const rawWidth = Number(node.style?.width ?? 250);
    const width = Number.isFinite(rawWidth) && rawWidth > 0 ? rawWidth : 250;
    const label = String(node.data?.label ?? node.id);
    const lines = wrapLabelLines(label, Math.max(18, Math.floor((width - 24) / 7)));
    const height = Math.max(46, lines.length * 16 + 22);
    const borderRaw = String(node.style?.border ?? "2px solid #2563eb");
    const strokeMatch = /#[0-9a-fA-F]{3,8}/.exec(borderRaw);
    return {
      id: node.id,
      x: node.position.x,
      y: node.position.y,
      width,
      height,
      fill: String(node.style?.background ?? "#dbeafe"),
      stroke: strokeMatch?.[0] ?? "#2563eb",
      color: String(node.style?.color ?? "#1e3a8a"),
      lines,
    };
  });

  const byId = new Map(nodeBoxes.map((b) => [b.id, b]));
  const maxX = Math.max(960, ...nodeBoxes.map((b) => b.x + b.width));
  const maxY = Math.max(520, ...nodeBoxes.map((b) => b.y + b.height));
  const pad = 36;
  const viewWidth = maxX + pad * 2;
  const viewHeight = maxY + pad * 2 + 28;

  const edgeSvg = edges
    .map((edge) => {
      const src = byId.get(edge.source);
      const tgt = byId.get(edge.target);
      if (!src || !tgt) return "";
      const x1 = src.x + src.width / 2;
      const y1 = src.y + src.height;
      const x2 = tgt.x + tgt.width / 2;
      const y2 = tgt.y;
      const midX = (x1 + x2) / 2;
      const midY = (y1 + y2) / 2;
      const labelEl = edge.label
        ? `<text x="${midX}" y="${midY - 4}" text-anchor="middle" font-family="system-ui, sans-serif" font-size="11" fill="#334155">${escapeXml(String(edge.label))}</text>`
        : "";
      return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="#64748b" stroke-width="1.6" marker-end="url(#arrow)" />${labelEl}`;
    })
    .join("");

  const nodeSvg = nodeBoxes
    .map((box) => {
      const startY = box.y + 22;
      const textEls = box.lines
        .map(
          (line, idx) =>
            `<text x="${box.x + box.width / 2}" y="${startY + idx * 16}" text-anchor="middle" font-family="system-ui, sans-serif" font-size="12" font-weight="600" fill="${escapeXml(box.color)}">${escapeXml(line)}</text>`
        )
        .join("");
      return `<rect x="${box.x}" y="${box.y}" width="${box.width}" height="${box.height}" rx="10" ry="10" fill="${escapeXml(box.fill)}" stroke="${escapeXml(box.stroke)}" stroke-width="2" />${textEls}`;
    })
    .join("");

  return [
    `<svg xmlns="http://www.w3.org/2000/svg" width="${viewWidth}" height="${viewHeight}" viewBox="0 0 ${viewWidth} ${viewHeight}">`,
    `<rect width="100%" height="100%" fill="#f8fafc" />`,
    `<defs><marker id="arrow" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto" markerUnits="strokeWidth"><path d="M0,0 L0,6 L9,3 z" fill="#64748b" /></marker></defs>`,
    `<text x="${pad}" y="26" font-family="system-ui, sans-serif" font-size="15" font-weight="700" fill="#0f172a">${escapeXml(title)}</text>`,
    `<g transform="translate(${pad}, ${pad + 16})">${edgeSvg}${nodeSvg}</g>`,
    `</svg>`,
  ].join("");
}
