import { describe, expect, it } from "vitest";
import { graphToStandaloneSvg, matrixToGraph } from "../flowchart-viewer/matrixToGraph";
import type { RuleConfigV31 } from "../rule-matrix/schema";
import { computeNextDraftVersionTag } from "../version-history/VersionHistoryPage";
import type { RuleSetRecord } from "@/lib/api/types";

const SAMPLE_CONFIG: RuleConfigV31 = {
  schema_version: "3.1",
  title: "Staj <Kuralları> & \"İlkeleri\"",
  global_toggles: {
    isg1_validity_academic_years: 2,
    exclude_public_holidays: true,
    allow_saturday_workday: false,
    count_half_day_public_holidays_as_full_workday: true,
  },
  limits: {
    semester_max_count: 1,
    summer_max_count: 2,
    first_year_semester_allowed: false,
    first_year_summer_max_count: 1,
  },
  isg1_policy: {
    validity_years: 2,
    fall_pass_start: "same_academic_year_semester",
    spring_pass_start: "same_academic_year_summer",
    validity_end: "end_of_following_academic_year_summer",
  },
  isg2_policy: {
    validity: "unlimited",
    start: "first_eligible_internship_period_after_passed_term",
    retroactive: false,
  },
  period_overrides: [],
  undefined_period_policy: "NOT_ELIGIBLE",
  review_status: "REVIEW_REQUIRED",
};

describe("graphToStandaloneSvg and computeNextDraftVersionTag", () => {
  it("exports valid standalone SVG with nodes, edges, arrowheads, and escaped XML", () => {
    const { nodes, edges } = matrixToGraph(SAMPLE_CONFIG);
    const svg = graphToStandaloneSvg(nodes, edges, SAMPLE_CONFIG.title);

    expect(svg.startsWith('<svg xmlns="http://www.w3.org/2000/svg"')).toBe(true);
    expect(svg.endsWith("</svg>")).toBe(true);
    expect(svg).toContain('id="arrow"');
    expect(svg).toContain("<rect ");
    expect(svg).toContain("<line ");
    expect(svg).toContain("&lt;Kuralları&gt; &amp; &quot;İlkeleri&quot;");
  });

  it("generates collision-safe draft version tags across gaps and deletes", () => {
    const makeRule = (tag: string): RuleSetRecord => ({
      id: tag,
      version_tag: tag,
      academic_year: "2026-2027",
      status: "ARCHIVED",
      lock_version: 1,
      effective_from: "2026-09-01",
      effective_until: null,
      created_by: "admin@erciyes.edu.tr",
      approved_by: null,
      created_at: "2026-09-01T00:00:00Z",
      config_json: SAMPLE_CONFIG,
    });

    expect(computeNextDraftVersionTag([])).toBe("v3.2.0-draft");
    expect(computeNextDraftVersionTag([makeRule("v3.1.0"), makeRule("v3.5.0-rb")])).toBe(
      "v3.6.0-draft"
    );
    expect(computeNextDraftVersionTag([makeRule("v3.1.0"), makeRule("v3.2.0-draft")])).toBe(
      "v3.3.0-draft"
    );
  });
});
