// @vitest-environment jsdom
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { AcademicCalendarPage } from "@/features/academic-calendar/AcademicCalendarPage";
import { AuditLogsPage } from "@/features/audit-logs/AuditLogsPage";
import { AuthProvider } from "@/features/auth/AuthContext";
import { LoginPage } from "@/features/auth/LoginPage";
import { RuleMatrixPage } from "@/features/rule-matrix/RuleMatrixPage";
import type { RuleConfigV31 } from "@/features/rule-matrix/schema";
import { VersionHistoryPage } from "@/features/version-history/VersionHistoryPage";
import { adminApi, ApiClientError } from "@/lib/api/client";
import type { AcademicPeriodRecord, CalendarDayRecord, RuleSetRecord } from "@/lib/api/types";

const SAMPLE_CONFIG: RuleConfigV31 = {
  schema_version: "3.1",
  title: "Staj Kuralları",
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
  period_overrides: [
    {
      override_id: "ov-test-1",
      profile_scope: "ISG1",
      academic_year_index: 2,
      period_type: "SUM",
      status: "REVIEW_REQUIRED",
      max_count_info: 1,
      reason: "Test istisna",
      effective_from: "2026-11-24",
      effective_until: null,
      source_reference: "Komisyon Notu",
    },
  ],
  undefined_period_policy: "NOT_ELIGIBLE",
  review_status: "REVIEW_REQUIRED",
};

const DRAFT_RULE: RuleSetRecord = {
  id: "rs-draft-1",
  version_tag: "v3.2.0-draft",
  academic_year: "2026-2027",
  status: "DRAFT",
  lock_version: 2,
  effective_from: "2026-11-24",
  effective_until: null,
  created_by: "admin@erciyes.edu.tr",
  approved_by: null,
  created_at: "2026-11-24T00:00:00Z",
  config_json: SAMPLE_CONFIG,
};

const PUBLISHED_RULE: RuleSetRecord = {
  ...DRAFT_RULE,
  id: "rs-pub-1",
  version_tag: "v3.1.0",
  status: "PUBLISHED",
  approved_by: "Komisyon Onayı",
};

function renderWithQuery(ui: React.ReactElement) {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return render(<QueryClientProvider client={qc}>{ui}</QueryClientProvider>);
}

describe("admin-web page flows (E-06)", () => {
  beforeEach(() => {
    vi.spyOn(adminApi, "me").mockRejectedValue(
      new ApiClientError(401, { code: "UNAUTHORIZED", message: "Giriş gerekli." })
    );
  });

  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
  });

  it("Login flow submits credentials and displays error on invalid login", async () => {
    const loginSpy = vi
      .spyOn(adminApi, "login")
      .mockRejectedValueOnce(
        new ApiClientError(401, { code: "INVALID_CREDENTIALS", message: "Hatalı parola." })
      )
      .mockResolvedValueOnce({
        access_token: "tok",
        token_type: "bearer",
        admin: {
          id: "adm-1",
          email: "komisyon@erciyes.edu.tr",
          full_name: "Test Admin",
          role: "ADMIN",
        },
      });

    renderWithQuery(
      <AuthProvider>
        <LoginPage />
      </AuthProvider>
    );

    const emailInput = screen.getByLabelText("Kurumsal E-posta");
    const passInput = screen.getByLabelText("Parola");
    fireEvent.change(emailInput, { target: { value: "komisyon@erciyes.edu.tr" } });
    fireEvent.change(passInput, { target: { value: "yanlis" } });
    fireEvent.click(screen.getByRole("button", { name: /Yönetim Paneline Gir/i }));

    await waitFor(() => {
      expect(screen.getByText(/Hatalı parola/i)).toBeTruthy();
    });

    fireEvent.change(passInput, { target: { value: "DogruParola123!" } });
    fireEvent.click(screen.getByRole("button", { name: /Yönetim Paneline Gir/i }));

    await waitFor(() => {
      expect(loginSpy).toHaveBeenCalledTimes(2);
      expect(loginSpy).toHaveBeenLastCalledWith("komisyon@erciyes.edu.tr", "DogruParola123!");
    });
  });

  it("Rule save flow toggles setting, saves draft, omits jargon, and exposes aria-labels", async () => {
    const onSaveDraft = vi.fn(async () => {});
    const onCreateDraft = vi.fn(async () => {});
    const onDeleteDraft = vi.fn(async () => {});

    render(
      <RuleMatrixPage
        activeDraft={DRAFT_RULE}
        onSaveDraft={onSaveDraft}
        onCreateDraft={onCreateDraft}
        onDeleteDraft={onDeleteDraft}
        saving={false}
        saveMessage={null}
      />
    );

    expect(screen.queryByText(/Taslağı Kaydet \(PATCH\)/i)).toBeNull();
    expect(screen.queryByText(/period_overrides/i)).toBeNull();
    expect(screen.getByRole("button", { name: "ov-test-1 istisnasını düzenle" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "ov-test-1 istisnasını sil" })).toBeTruthy();

    fireEvent.click(screen.getByLabelText("Cumartesi İş Günü Sayılabilsin"));
    fireEvent.click(screen.getByRole("button", { name: "Taslağı Kaydet" }));

    await waitFor(() => {
      expect(onSaveDraft).toHaveBeenCalledTimes(1);
    });
    expect(onSaveDraft).toHaveBeenCalledWith(
      expect.objectContaining({
        global_toggles: expect.objectContaining({
          allow_saturday_workday: true,
        }),
      })
    );
  });

  it("Publish flow starts with empty approval ref, auto-simulates diff, requires decision/date, and sends lock_version", async () => {
    const simSpy = vi.spyOn(adminApi, "simulateRuleSet").mockResolvedValue({
      baseline_rule_set_id: "rs-pub-1",
      draft_rule_set_id: "rs-draft-1",
      summary: { total_profiles: 1, changed_profiles: 1, unchanged_profiles: 0 },
      profile_diffs: [
        {
          profile_id: "p1",
          profile_label: "İSG 1 — 2. Sınıf Güz",
          before_status: "ELIGIBLE",
          after_status: "REVIEW_REQUIRED",
          changed: true,
          affected_periods: [{ period: "Y2_SUM", before: "ELIGIBLE", after: "REVIEW_REQUIRED" }],
        },
      ],
    });
    const pubSpy = vi.spyOn(adminApi, "publishRuleSet").mockResolvedValue({
      ...DRAFT_RULE,
      status: "PUBLISHED",
      version_tag: "v3.2.0",
    });
    const onRefresh = vi.fn(async () => {});

    renderWithQuery(
      <VersionHistoryPage ruleSets={[DRAFT_RULE, PUBLISHED_RULE]} onRefresh={onRefresh} />
    );

    expect(screen.getByRole("button", { name: "v3.2.0-draft taslağını sil" })).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "Yayınla" }));

    // Auto-simulates diff inside the publish dialog
    await waitFor(() => {
      expect(simSpy).toHaveBeenCalledWith("rs-draft-1");
      expect(screen.getAllByText(/İSG 1 — 2. Sınıf Güz/i).length).toBeGreaterThanOrEqual(2);
    });

    const refInput = screen.getByLabelText(/Komisyon Onay Referansı/i) as HTMLInputElement;
    const confirmBtn = screen.getByRole("button", { name: "Onayla ve Yayınla" }) as HTMLButtonElement;
    expect(refInput.value).toBe("");
    expect(confirmBtn.disabled).toBe(true);

    // Text without decision number or date stays disabled
    fireEvent.change(refInput, { target: { value: "Komisyon onayı" } });
    expect(confirmBtn.disabled).toBe(true);

    // Entering a decision number enables publish and sends lock_version
    fireEvent.change(refInput, { target: { value: "Karar No: 2026/12" } });
    expect(confirmBtn.disabled).toBe(false);
    fireEvent.click(confirmBtn);

    await waitFor(() => {
      expect(pubSpy).toHaveBeenCalledWith("rs-draft-1", "Karar No: 2026/12", 2);
      expect(onRefresh).toHaveBeenCalledTimes(1);
    });
  });

  it("Publish dialog handles 409 RULE_LOCK_CONFLICT with clear message and refresh action", async () => {
    vi.spyOn(adminApi, "simulateRuleSet").mockResolvedValue({
      baseline_rule_set_id: "rs-pub-1",
      draft_rule_set_id: "rs-draft-1",
      summary: { total_profiles: 1, changed_profiles: 0, unchanged_profiles: 1 },
      profile_diffs: [],
    });
    vi.spyOn(adminApi, "publishRuleSet").mockRejectedValue(
      new ApiClientError(409, {
        code: "RULE_LOCK_CONFLICT",
        message: "Taslak başka bir yönetici tarafından güncellendi.",
      })
    );
    const onRefresh = vi.fn(async () => {});

    renderWithQuery(
      <VersionHistoryPage ruleSets={[DRAFT_RULE, PUBLISHED_RULE]} onRefresh={onRefresh} />
    );

    fireEvent.click(screen.getByRole("button", { name: "Yayınla" }));
    await waitFor(() => {
      expect(screen.getByLabelText(/Komisyon Onay Referansı/i)).toBeTruthy();
    });

    fireEvent.change(screen.getByLabelText(/Komisyon Onay Referansı/i), {
      target: { value: "29.12.2026" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Onayla ve Yayınla" }));

    await waitFor(() => {
      expect(screen.getByText(/başka bir yönetici tarafından güncellendi/i)).toBeTruthy();
    });

    fireEvent.click(screen.getByRole("button", { name: "Listeyi Yenile" }));
    await waitFor(() => {
      expect(onRefresh).toHaveBeenCalledTimes(1);
    });
  });

  it("AuditLogsPage renders published rule entry and applies action/date filters", async () => {
    const listSpy = vi.spyOn(adminApi, "listAuditLogs").mockResolvedValue({
      items: [
        {
          id: "aud-1",
          admin_id: "komisyon@erciyes.edu.tr",
          action: "rule_set.published",
          entity_type: "rule_sets",
          entity_id: "rs-draft-1",
          payload_summary: { version_tag: "v3.2.0", approved_by: "Karar No: 2026/12" },
          created_at: "2026-12-29T10:30:00Z",
        },
      ],
      total: 1,
    });

    renderWithQuery(<AuditLogsPage />);

    await waitFor(() => {
      expect(screen.getByText("komisyon@erciyes.edu.tr")).toBeTruthy();
      expect(screen.getByText(/v3\.2\.0/)).toBeTruthy();
      expect(screen.getByText(/Karar No: 2026\/12/)).toBeTruthy();
    });

    fireEvent.change(screen.getByLabelText("İşlem Türü"), {
      target: { value: "rule_set.published" },
    });
    fireEvent.change(screen.getByLabelText("Başlangıç Tarihi"), {
      target: { value: "2026-12-01" },
    });

    await waitFor(() => {
      expect(listSpy).toHaveBeenLastCalledWith(
        expect.objectContaining({
          action: "rule_set.published",
          from_date: "2026-12-01",
        })
      );
    });
  });

  it("Calendar flow renders periods/holidays, creates holiday, and provides aria-labels for all icon buttons", async () => {
    const periods: AcademicPeriodRecord[] = [
      {
        id: "Y2_SUM",
        academic_year: "2026-2027",
        academic_year_index: 2,
        period_type: "SUM",
        start_date: "2027-06-14",
        end_date: "2027-09-10",
        internship_start_date: "2027-06-21",
        internship_end_date: "2027-09-04",
      },
    ];
    const days: CalendarDayRecord[] = [
      {
        id: "cal-1",
        date: "2027-10-29",
        name: "Cumhuriyet Bayramı",
        day_type: "PUBLIC_HOLIDAY",
        is_half_day: false,
        is_workday_override: false,
        source: "Resmî Gazete",
      },
    ];
    vi.spyOn(adminApi, "listAcademicPeriods").mockResolvedValue(periods);
    vi.spyOn(adminApi, "listCalendarDays").mockResolvedValue(days);
    const createDaySpy = vi.spyOn(adminApi, "createCalendarDay").mockResolvedValue({
      id: "cal-2",
      date: "2027-05-01",
      name: "Emek ve Dayanışma Günü",
      day_type: "PUBLIC_HOLIDAY",
      is_half_day: false,
      is_workday_override: false,
      source: "Resmî Gazete",
    });

    renderWithQuery(<AcademicCalendarPage />);

    await waitFor(() => {
      expect(screen.getByText("Y2_SUM")).toBeTruthy();
      expect(screen.getByText("Cumhuriyet Bayramı")).toBeTruthy();
    });

    expect(screen.getByRole("button", { name: "Y2_SUM dönemini düzenle" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "Y2_SUM dönemini sil" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "2027-10-29 tatil kaydını düzenle" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "2027-10-29 tatil kaydını sil" })).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "Tatil Ekle" }));
    await waitFor(() => {
      expect(createDaySpy).toHaveBeenCalledTimes(1);
      expect(screen.getByText(/2027-05-01 tatil kaydı eklendi/i)).toBeTruthy();
    });
  });
});
