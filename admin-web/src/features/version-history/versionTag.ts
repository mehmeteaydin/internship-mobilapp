import type { RuleSetRecord } from "@/lib/api/types";

export function computeNextDraftVersionTag(ruleSets: RuleSetRecord[]): string {
  const existingTags = new Set(ruleSets.map((r) => r.version_tag));
  let maxMinor = 1;
  for (const rs of ruleSets) {
    const match = /^v3\.(\d+)\./.exec(rs.version_tag);
    if (match) {
      maxMinor = Math.max(maxMinor, Number(match[1]));
    }
  }
  let candidateMinor = maxMinor + 1;
  while (existingTags.has(`v3.${candidateMinor}.0-draft`)) {
    candidateMinor += 1;
  }
  return `v3.${candidateMinor}.0-draft`;
}
