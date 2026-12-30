import type { EligibilityStatus } from "@/features/rule-matrix/schema";

const STATUS_LABELS: Record<EligibilityStatus, string> = {
  ELIGIBLE: "Uygun",
  NOT_ELIGIBLE: "Uygun değil",
  REVIEW_REQUIRED: "Komisyon incelemesi",
  CONDITIONAL_ELIGIBLE: "Koşullu uygun",
};

export function statusLabel(status: EligibilityStatus): string {
  return STATUS_LABELS[status] ?? status;
}

/** `Y3_SUM` -> `3. Sınıf Yaz` */
export function periodLabel(periodId: string): string {
  const match = /^Y(\d+)_(SEM|SUM)$/.exec(periodId);
  if (!match) return periodId;
  return `${match[1]}. Sınıf ${match[2] === "SEM" ? "Sömestr" : "Yaz"}`;
}
