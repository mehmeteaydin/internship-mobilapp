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

const RECORD_STATUS_LABELS: Record<string, string> = {
  DRAFT: "Taslak",
  PUBLISHED: "Yayında",
  ARCHIVED: "Arşiv",
  ACTIVE: "Aktif",
  PENDING: "Sırada",
  RUNNING: "Çalışıyor",
  SUCCEEDED: "Tamamlandı",
  FAILED: "Başarısız",
  ANSWERED: "Yanıtlandı",
  OUT_OF_SCOPE: "Kapsam dışı",
  ELIGIBILITY_REDIRECT: "Transkript analizine yönlendirildi",
  PROMPT_INJECTION_BLOCKED: "Engellendi",
};

export function recordStatusLabel(status: string): string {
  return RECORD_STATUS_LABELS[status] ?? status;
}
