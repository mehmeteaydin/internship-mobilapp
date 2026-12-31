import type { RuleConfigV31 } from "@/features/rule-matrix/schema";
import { mockStore } from "./mockStore";
import type {
  AcademicPeriodRecord,
  AdminUser,
  ApiErrorEnvelope,
  AssistantAskResponse,
  AuditLogRecord,
  AuditLogsPageResponse,
  CalendarDayRecord,
  CourseAliasRecord,
  DocumentTemplateRecord,
  LoginResponse,
  RagReindexJobRecord,
  RagSourceRecord,
  RagUrlSyncResponse,
  RuleSetRecord,
  SimulateDiffResponse,
} from "./types";

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "http://localhost:8000";
const RAW_USE_MOCK = (import.meta.env.VITE_USE_MOCK_API as string | undefined)?.trim().toLowerCase();
const USE_MOCK = RAW_USE_MOCK ? RAW_USE_MOCK === "true" : Boolean(import.meta.env.DEV);

type RefreshOutcome =
  | { ok: true }
  | { ok: false; reason: "unauthorized" }
  | { ok: false; reason: "transient"; status: number; message: string };

const MAX_REFRESH_ATTEMPTS = 3;
const defaultRefreshSleep = (ms: number): Promise<void> =>
  new Promise((resolve) => setTimeout(resolve, ms));

let accessToken: string | null = null;
let mockAuthenticated = false;
let refreshPromise: Promise<RefreshOutcome> | null = null;
let unauthorizedHandler: (() => void) | null = null;
let transientErrorHandler: ((message: string | null) => void) | null = null;
let refreshSleepFn: (ms: number) => Promise<void> = defaultRefreshSleep;

export class ApiClientError extends Error {
  status: number;
  envelope: ApiErrorEnvelope;

  constructor(status: number, envelope: ApiErrorEnvelope) {
    super(envelope.message);
    this.status = status;
    this.envelope = envelope;
  }
}

export function setAccessToken(token: string | null): void {
  accessToken = token;
}

export function getAccessToken(): string | null {
  return accessToken;
}

export function setUnauthorizedHandler(cb: (() => void) | null): void {
  unauthorizedHandler = cb;
}

export function setTransientErrorHandler(cb: ((message: string | null) => void) | null): void {
  transientErrorHandler = cb;
}

export function setRefreshSleepForTests(fn: ((ms: number) => Promise<void>) | null): void {
  refreshSleepFn = fn ?? defaultRefreshSleep;
}

export function isAuthFailureError(err: unknown): boolean {
  return err instanceof ApiClientError && (err.status === 401 || err.status === 403);
}

function parseRetryAfterMs(header: string | null, fallbackMs: number): number {
  if (!header || !header.trim()) return fallbackMs;
  const trimmed = header.trim();
  const seconds = Number(trimmed);
  if (Number.isFinite(seconds) && seconds >= 0) {
    return Math.min(30_000, Math.round(seconds * 1000));
  }
  const parsedDate = Date.parse(trimmed);
  if (!Number.isNaN(parsedDate)) {
    return Math.min(30_000, Math.max(0, parsedDate - Date.now()));
  }
  return fallbackMs;
}

async function tryRefreshAccessToken(): Promise<RefreshOutcome> {
  if (refreshPromise) {
    return refreshPromise;
  }
  refreshPromise = (async (): Promise<RefreshOutcome> => {
    try {
      for (let attempt = 1; attempt <= MAX_REFRESH_ATTEMPTS; attempt += 1) {
        const backoffMs = 500 * 2 ** (attempt - 1);
        let res: Response;
        try {
          res = await fetch(`${API_BASE_URL}/api/v1/admin/auth/refresh`, {
            method: "POST",
            credentials: "include",
            headers: { "Content-Type": "application/json" },
          });
        } catch {
          if (attempt < MAX_REFRESH_ATTEMPTS) {
            await refreshSleepFn(backoffMs);
            continue;
          }
          const message = "Sunucuya ulaşılamıyor. Bağlantınızı kontrol edip tekrar deneyin.";
          transientErrorHandler?.(message);
          return { ok: false, reason: "transient", status: 0, message };
        }

        if (res.ok) {
          const data = (await res.json()) as { access_token: string };
          accessToken = data.access_token;
          transientErrorHandler?.(null);
          return { ok: true };
        }

        if (res.status === 401 || res.status === 403) {
          accessToken = null;
          transientErrorHandler?.(null);
          unauthorizedHandler?.();
          return { ok: false, reason: "unauthorized" };
        }

        if (res.status === 429) {
          if (attempt < MAX_REFRESH_ATTEMPTS) {
            const waitMs = parseRetryAfterMs(res.headers.get("Retry-After"), backoffMs);
            await refreshSleepFn(waitMs);
            continue;
          }
          const message = "Sunucu şu an yoğun (429). Oturumunuz korunuyor, lütfen tekrar deneyin.";
          transientErrorHandler?.(message);
          return { ok: false, reason: "transient", status: 429, message };
        }

        if (attempt < MAX_REFRESH_ATTEMPTS) {
          await refreshSleepFn(backoffMs);
          continue;
        }
        const message = "Sunucuya ulaşılamıyor. Oturumunuz korunuyor, lütfen tekrar deneyin.";
        transientErrorHandler?.(message);
        return { ok: false, reason: "transient", status: res.status, message };
      }

      const message = "Sunucuya ulaşılamıyor. Oturumunuz korunuyor, lütfen tekrar deneyin.";
      transientErrorHandler?.(message);
      return { ok: false, reason: "transient", status: 0, message };
    } finally {
      refreshPromise = null;
    }
  })();
  return refreshPromise;
}

export async function parseErrorEnvelope(
  res: Response,
  fallbackMessage: string
): Promise<ApiErrorEnvelope> {
  const fallback: ApiErrorEnvelope = {
    code: `HTTP_${res.status}`,
    message: res.statusText || fallbackMessage,
  };
  try {
    const body = (await res.json()) as {
      detail?: ApiErrorEnvelope | string;
      error?: ApiErrorEnvelope;
    } & Partial<ApiErrorEnvelope>;
    if (body.code && body.message) {
      return body as ApiErrorEnvelope;
    }
    if (body.detail && typeof body.detail === "object" && body.detail.code && body.detail.message) {
      return body.detail;
    }
    if (typeof body.detail === "string" && body.detail.trim()) {
      return { code: fallback.code, message: body.detail };
    }
    if (body.error && typeof body.error === "object" && body.error.code && body.error.message) {
      return body.error;
    }
  } catch {
    // ignore non-json body
  }
  return fallback;
}

async function requestWithResponse<T>(
  path: string,
  init: RequestInit = {},
  retry = true
): Promise<{ data: T; response: Response }> {
  const headers = new Headers(init.headers);
  if (!(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (accessToken) {
    headers.set("Authorization", `Bearer ${accessToken}`);
  }

  let res: Response;
  try {
    res = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers,
      credentials: "include",
    });
  } catch {
    throw new ApiClientError(0, {
      code: "NETWORK_ERROR",
      message: "Sunucuya ulaşılamıyor. Bağlantınızı kontrol edip tekrar deneyin.",
    });
  }

  if (
    res.status === 401 &&
    retry &&
    !path.includes("/admin/auth/login") &&
    !path.includes("/admin/auth/refresh")
  ) {
    const outcome = await tryRefreshAccessToken();
    if (outcome.ok) {
      return requestWithResponse<T>(path, init, false);
    }
    if (outcome.reason === "transient") {
      throw new ApiClientError(outcome.status, {
        code: "SERVER_UNREACHABLE",
        message: outcome.message,
      });
    }
  }

  if (!res.ok) {
    const envelope = await parseErrorEnvelope(res, "İstek başarısız oldu");
    throw new ApiClientError(res.status, envelope);
  }

  transientErrorHandler?.(null);

  if (res.status === 204) {
    return { data: undefined as T, response: res };
  }
  return { data: (await res.json()) as T, response: res };
}

async function request<T>(path: string, init: RequestInit = {}, retry = true): Promise<T> {
  const { data } = await requestWithResponse<T>(path, init, retry);
  return data;
}

export const adminApi = {
  isMockMode: USE_MOCK,

  async login(email: string, password: string): Promise<LoginResponse> {
    if (USE_MOCK) {
      if (!email.includes("@") || password.length < 4) {
        throw new ApiClientError(401, {
          code: "INVALID_CREDENTIALS",
          message: "Geçersiz e-posta veya parola.",
        });
      }
      mockAuthenticated = true;
      accessToken = "mock-jwt-access-token";
      return {
        access_token: accessToken,
        token_type: "bearer",
        admin: { ...mockStore.admin, email },
      };
    }
    const data = await request<LoginResponse>("/api/v1/admin/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    accessToken = data.access_token;
    return data;
  },

  async me(): Promise<AdminUser> {
    if (USE_MOCK) {
      if (!mockAuthenticated) {
        throw new ApiClientError(401, { code: "UNAUTHORIZED", message: "Oturum gerekli." });
      }
      return mockStore.admin;
    }
    return request<AdminUser>("/api/v1/admin/auth/me");
  },

  async logout(): Promise<void> {
    if (USE_MOCK) {
      mockAuthenticated = false;
      accessToken = null;
      return;
    }
    await request<void>("/api/v1/admin/auth/logout", { method: "POST" });
    accessToken = null;
  },

  // Rule sets
  async listRuleSets(): Promise<RuleSetRecord[]> {
    if (USE_MOCK) return [...mockStore.ruleSets];
    return request<RuleSetRecord[]>("/api/v1/admin/rules");
  },

  async updateRuleDraft(
    id: string,
    payload: { config_json: RuleConfigV31; lock_version: number }
  ): Promise<RuleSetRecord> {
    if (USE_MOCK) {
      const target = mockStore.ruleSets.find((r) => r.id === id);
      if (!target) {
        throw new ApiClientError(404, { code: "RULE_NOT_FOUND", message: "Kural seti bulunamadı." });
      }
      if (target.status !== "DRAFT") {
        throw new ApiClientError(409, {
          code: "RULE_NOT_DRAFT",
          message: "Yayınlanmış kural sürümleri değiştirilemez; yeni taslak oluşturun.",
        });
      }
      if (target.lock_version !== payload.lock_version) {
        throw new ApiClientError(409, {
          code: "LOCK_VERSION_CONFLICT",
          message: "Kural seti başka bir yönetici tarafından güncellendi.",
        });
      }
      target.config_json = JSON.parse(JSON.stringify(payload.config_json)) as RuleConfigV31;
      target.lock_version += 1;
      return { ...target };
    }
    return request<RuleSetRecord>(`/api/v1/admin/rules/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  async createDraftFrom(sourceId: string, versionTag: string): Promise<RuleSetRecord> {
    if (USE_MOCK) {
      const base = mockStore.ruleSets.find((r) => r.id === sourceId) ?? mockStore.ruleSets[0];
      const draft: RuleSetRecord = {
        id: `ruleset-${Date.now()}`,
        version_tag: versionTag,
        academic_year: base.academic_year,
        status: "DRAFT",
        lock_version: 1,
        effective_from: new Date().toISOString().slice(0, 10),
        effective_until: null,
        created_by: mockStore.admin.email,
        approved_by: null,
        created_at: new Date().toISOString(),
        config_json: JSON.parse(JSON.stringify(base.config_json)) as RuleConfigV31,
      };
      mockStore.ruleSets.unshift(draft);
      return draft;
    }
    return request<RuleSetRecord>("/api/v1/admin/rules", {
      method: "POST",
      body: JSON.stringify({ source_id: sourceId, version_tag: versionTag }),
    });
  },

  async simulateRuleSet(id: string): Promise<SimulateDiffResponse> {
    if (USE_MOCK) return mockStore.simulateAgainstPublished(id);
    return request<SimulateDiffResponse>(`/api/v1/admin/rules/${id}/simulate`, { method: "POST" });
  },

  async publishRuleSet(
    id: string,
    approvedBy: string,
    lockVersion?: number
  ): Promise<RuleSetRecord> {
    if (USE_MOCK) {
      const target = mockStore.ruleSets.find((r) => r.id === id);
      if (!target) {
        throw new ApiClientError(404, { code: "RULE_NOT_FOUND", message: "Kural seti bulunamadı." });
      }
      if (target.status !== "DRAFT") {
        throw new ApiClientError(409, {
          code: "RULE_NOT_DRAFT",
          message: "Yalnızca taslak sürümler yayınlanabilir.",
        });
      }
      if (lockVersion !== undefined && target.lock_version !== lockVersion) {
        throw new ApiClientError(409, {
          code: "RULE_LOCK_CONFLICT",
          message: "Taslak başka bir yönetici tarafından güncellendi; lütfen sayfayı yenileyip tekrar deneyin.",
        });
      }
      const originalTag = target.version_tag;
      const cleanTag = originalTag.replace(/-draft$/i, "").trim() || originalTag;
      if (
        cleanTag !== originalTag &&
        mockStore.ruleSets.some((r) => r.id !== target.id && r.version_tag === cleanTag)
      ) {
        throw new ApiClientError(409, {
          code: "RULE_VERSION_ALREADY_EXISTS",
          message: `'${cleanTag}' kural sürüm etiketi zaten mevcut.`,
        });
      }
      for (const r of mockStore.ruleSets) {
        if (r.status === "PUBLISHED") r.status = "ARCHIVED";
      }
      target.version_tag = cleanTag;
      target.lock_version += 1;
      target.status = "PUBLISHED";
      target.approved_by = approvedBy;
      mockStore.auditLogs.unshift({
        id: `audit-${Date.now()}`,
        admin_id: mockStore.admin.email,
        action: "rule_set.published",
        entity_type: "rule_sets",
        entity_id: target.id,
        payload_summary: {
          version_tag: target.version_tag,
          original_version_tag: originalTag,
          approved_by: approvedBy,
        },
        created_at: new Date().toISOString(),
      });
      return { ...target };
    }
    const body: { approved_by: string; lock_version?: number } = { approved_by: approvedBy };
    if (lockVersion !== undefined) {
      body.lock_version = lockVersion;
    }
    return request<RuleSetRecord>(`/api/v1/admin/rules/${id}/publish`, {
      method: "POST",
      body: JSON.stringify(body),
    });
  },

  async listAuditLogs(params?: {
    action?: string;
    entity_type?: string;
    from_date?: string;
    to_date?: string;
    limit?: number;
    offset?: number;
  }): Promise<AuditLogsPageResponse> {
    if (USE_MOCK) {
      let filtered = [...mockStore.auditLogs];
      if (params?.action?.trim()) {
        filtered = filtered.filter((item) => item.action === params.action?.trim());
      }
      if (params?.entity_type?.trim()) {
        filtered = filtered.filter((item) => item.entity_type === params.entity_type?.trim());
      }
      if (params?.from_date?.trim()) {
        const fromIso = `${params.from_date.trim()}T00:00:00Z`;
        filtered = filtered.filter((item) => item.created_at >= fromIso);
      }
      if (params?.to_date?.trim()) {
        const toIso = `${params.to_date.trim()}T23:59:59Z`;
        filtered = filtered.filter((item) => item.created_at <= toIso);
      }
      const offset = params?.offset ?? 0;
      const limit = params?.limit ?? 50;
      return {
        items: filtered.slice(offset, offset + limit),
        total: filtered.length,
      };
    }

    const search = new URLSearchParams();
    if (params?.action?.trim()) search.set("action", params.action.trim());
    if (params?.entity_type?.trim()) search.set("entity_type", params.entity_type.trim());
    if (params?.from_date?.trim()) search.set("from_date", params.from_date.trim());
    if (params?.to_date?.trim()) search.set("to_date", params.to_date.trim());
    if (params?.limit !== undefined) search.set("limit", String(params.limit));
    if (params?.offset !== undefined) search.set("offset", String(params.offset));
    const qs = search.toString() ? `?${search.toString()}` : "";

    const { data, response } = await requestWithResponse<AuditLogRecord[]>(
      `/api/v1/admin/audit-logs${qs}`
    );
    const totalHeader = response.headers.get("X-Total-Count");
    const parsedTotal = totalHeader !== null ? Number(totalHeader) : Number.NaN;
    return {
      items: data,
      total: Number.isFinite(parsedTotal) && parsedTotal >= 0 ? parsedTotal : null,
    };
  },

  async rollbackRuleSet(id: string): Promise<RuleSetRecord> {
    if (USE_MOCK) {
      const old = mockStore.ruleSets.find((r) => r.id === id);
      if (!old) {
        throw new ApiClientError(404, { code: "RULE_NOT_FOUND", message: "Kural seti bulunamadı." });
      }
      for (const r of mockStore.ruleSets) {
        if (r.status === "PUBLISHED") r.status = "ARCHIVED";
      }
      const rolledBack: RuleSetRecord = {
        id: `ruleset-rb-${Date.now()}`,
        version_tag: `${old.version_tag}-rb`,
        academic_year: old.academic_year,
        status: "PUBLISHED",
        lock_version: 1,
        effective_from: new Date().toISOString().slice(0, 10),
        effective_until: null,
        created_by: mockStore.admin.email,
        approved_by: `Rollback (${old.version_tag})`,
        created_at: new Date().toISOString(),
        config_json: JSON.parse(JSON.stringify(old.config_json)) as RuleConfigV31,
      };
      mockStore.ruleSets.unshift(rolledBack);
      return rolledBack;
    }
    return request<RuleSetRecord>(`/api/v1/admin/rules/${id}/rollback`, { method: "POST" });
  },

  async deleteRuleDraft(id: string): Promise<void> {
    if (USE_MOCK) {
      const target = mockStore.ruleSets.find((r) => r.id === id);
      if (!target) {
        throw new ApiClientError(404, { code: "RULE_NOT_FOUND", message: "Kural seti bulunamadı." });
      }
      if (target.status !== "DRAFT") {
        throw new ApiClientError(409, {
          code: "RULE_NOT_DRAFT",
          message: "Yalnızca DRAFT durumundaki taslak sürümler silinebilir.",
        });
      }
      mockStore.ruleSets = mockStore.ruleSets.filter((r) => r.id !== id);
      return;
    }
    await request<void>(`/api/v1/admin/rules/${id}`, { method: "DELETE" });
  },

  // Course aliases
  async listCourseAliases(includeInactive = true): Promise<CourseAliasRecord[]> {
    if (USE_MOCK) {
      return includeInactive
        ? [...mockStore.courseAliases]
        : mockStore.courseAliases.filter((a) => a.is_active);
    }
    const qs = includeInactive ? "?include_inactive=true" : "";
    return request<CourseAliasRecord[]>(`/api/v1/admin/course-aliases${qs}`);
  },

  async createCourseAlias(
    payload: Omit<CourseAliasRecord, "id" | "updated_by" | "updated_at">
  ): Promise<CourseAliasRecord> {
    if (USE_MOCK) {
      const item: CourseAliasRecord = {
        ...payload,
        id: `alias-${Date.now()}`,
        updated_by: mockStore.admin.email,
        updated_at: new Date().toISOString(),
      };
      mockStore.courseAliases.push(item);
      return item;
    }
    return request<CourseAliasRecord>("/api/v1/admin/course-aliases", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async updateCourseAlias(
    id: string,
    payload: Partial<Omit<CourseAliasRecord, "id" | "updated_by" | "updated_at">>
  ): Promise<CourseAliasRecord> {
    if (USE_MOCK) {
      const target = mockStore.courseAliases.find((a) => a.id === id);
      if (!target) {
        throw new ApiClientError(404, { code: "ALIAS_NOT_FOUND", message: "Ders takma adı bulunamadı." });
      }
      Object.assign(target, payload, {
        updated_by: mockStore.admin.email,
        updated_at: new Date().toISOString(),
      });
      return { ...target };
    }
    return request<CourseAliasRecord>(`/api/v1/admin/course-aliases/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  async deleteCourseAlias(id: string): Promise<void> {
    if (USE_MOCK) {
      mockStore.courseAliases = mockStore.courseAliases.filter((a) => a.id !== id);
      return;
    }
    await request<void>(`/api/v1/admin/course-aliases/${id}`, { method: "DELETE" });
  },

  // Academic periods & calendar days
  async listAcademicPeriods(): Promise<AcademicPeriodRecord[]> {
    if (USE_MOCK) return [...mockStore.academicPeriods];
    return request<AcademicPeriodRecord[]>("/api/v1/admin/academic-periods");
  },

  async createAcademicPeriod(payload: AcademicPeriodRecord): Promise<AcademicPeriodRecord> {
    if (USE_MOCK) {
      mockStore.academicPeriods.push(payload);
      return payload;
    }
    return request<AcademicPeriodRecord>("/api/v1/admin/academic-periods", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async updateAcademicPeriod(
    id: string,
    payload: Partial<Omit<AcademicPeriodRecord, "id">>
  ): Promise<AcademicPeriodRecord> {
    if (USE_MOCK) {
      const target = mockStore.academicPeriods.find((p) => p.id === id);
      if (!target) {
        throw new ApiClientError(404, { code: "PERIOD_NOT_FOUND", message: "Akademik dönem bulunamadı." });
      }
      Object.assign(target, payload);
      return { ...target };
    }
    return request<AcademicPeriodRecord>(`/api/v1/admin/academic-periods/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  async deleteAcademicPeriod(id: string): Promise<void> {
    if (USE_MOCK) {
      mockStore.academicPeriods = mockStore.academicPeriods.filter((p) => p.id !== id);
      return;
    }
    await request<void>(`/api/v1/admin/academic-periods/${id}`, { method: "DELETE" });
  },

  async listCalendarDays(): Promise<CalendarDayRecord[]> {
    if (USE_MOCK) return [...mockStore.calendarDays];
    return request<CalendarDayRecord[]>("/api/v1/admin/calendar-days");
  },

  async createCalendarDay(payload: Omit<CalendarDayRecord, "id">): Promise<CalendarDayRecord> {
    if (USE_MOCK) {
      const item: CalendarDayRecord = { ...payload, id: `cal-${Date.now()}` };
      mockStore.calendarDays.push(item);
      return item;
    }
    return request<CalendarDayRecord>("/api/v1/admin/calendar-days", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async updateCalendarDay(
    id: string,
    payload: Partial<Omit<CalendarDayRecord, "id">>
  ): Promise<CalendarDayRecord> {
    if (USE_MOCK) {
      const target = mockStore.calendarDays.find((c) => c.id === id);
      if (!target) {
        throw new ApiClientError(404, { code: "CALENDAR_DAY_NOT_FOUND", message: "Takvim günü bulunamadı." });
      }
      Object.assign(target, payload);
      return { ...target };
    }
    return request<CalendarDayRecord>(`/api/v1/admin/calendar-days/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  async deleteCalendarDay(id: string): Promise<void> {
    if (USE_MOCK) {
      mockStore.calendarDays = mockStore.calendarDays.filter((c) => c.id !== id);
      return;
    }
    await request<void>(`/api/v1/admin/calendar-days/${id}`, { method: "DELETE" });
  },

  // Templates
  async listTemplates(includeArchived = false): Promise<DocumentTemplateRecord[]> {
    if (USE_MOCK) {
      return includeArchived
        ? [...mockStore.templates]
        : mockStore.templates.filter((t) => !t.archived_at);
    }
    const qs = includeArchived ? "?include_archived=true" : "";
    return request<DocumentTemplateRecord[]>(`/api/v1/admin/templates${qs}`);
  },

  async uploadTemplate(formData: FormData): Promise<DocumentTemplateRecord> {
    if (USE_MOCK) {
      const templateKey = String(formData.get("template_key") || "erciyes_mandatory_internship_form");
      const name = String(formData.get("name") || "Yeni Staj Şablonu");
      const version = String(formData.get("version") || "3.2.0");
      const uploadedFile = formData.get("file");
      const fileName = uploadedFile instanceof File ? uploadedFile.name : `${name.toLowerCase().replace(/\s+/g, "_")}.docx`;
      const isPdf = fileName.toLowerCase().endsWith(".pdf");
      const isFillable = ["internship_application_form", "erciyes_mandatory_internship_form", "erciyes_control_form"].includes(templateKey);
      const tpl: DocumentTemplateRecord = {
        id: `tpl-${Date.now()}`,
        template_key: templateKey,
        name,
        version,
        file_path: `assets/templates/${fileName}`,
        checksum: `sha256:${Math.random().toString(16).slice(2, 18)}`,
        placeholders_json: isFillable
          ? ["student_name", "student_no", "start_date", "end_date", "work_days", "company_name"]
          : [],
        is_active: false,
        uploaded_by: mockStore.admin.email,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
        archived_at: null,
        file_format: isPdf ? "pdf" : "docx",
        is_fillable: isFillable,
        supports_pdf_overlay: templateKey === "erciyes_control_form" && isPdf,
        category: templateKey.includes("petition")
          ? "petition"
          : templateKey.includes("guide")
            ? "guide"
            : templateKey.endsWith("_tr")
              ? "report_tr"
              : templateKey.endsWith("_en")
                ? "report_en"
                : "application_form",
      };
      mockStore.templates.unshift(tpl);
      return tpl;
    }
    return request<DocumentTemplateRecord>("/api/v1/admin/templates", {
      method: "POST",
      body: formData,
    });
  },

  async activateTemplate(id: string): Promise<DocumentTemplateRecord> {
    if (USE_MOCK) {
      const target = mockStore.templates.find((t) => t.id === id);
      if (!target) {
        throw new ApiClientError(404, { code: "TEMPLATE_NOT_FOUND", message: "Şablon bulunamadı." });
      }
      for (const t of mockStore.templates) {
        if (t.template_key === target.template_key) t.is_active = false;
      }
      target.is_active = true;
      target.updated_at = new Date().toISOString();
      return { ...target };
    }
    return request<DocumentTemplateRecord>(`/api/v1/admin/templates/${id}/activate`, {
      method: "PATCH",
    });
  },

  async archiveTemplate(id: string): Promise<void> {
    if (USE_MOCK) {
      const target = mockStore.templates.find((t) => t.id === id);
      if (target?.is_active) {
        throw new ApiClientError(409, {
          code: "ACTIVE_TEMPLATE_CANNOT_ARCHIVE",
          message: "Aktif şablon arşivlenemez.",
        });
      }
      if (target) target.archived_at = new Date().toISOString();
      return;
    }
    await request<void>(`/api/v1/admin/templates/${id}`, { method: "DELETE" });
  },

  getTemplateDownloadUrl(id: string): string {
    return `${API_BASE_URL}/api/v1/admin/templates/${id}/download`;
  },

  async downloadTemplate(id: string, fallbackFilename: string): Promise<void> {
    if (USE_MOCK) {
      const target = mockStore.templates.find((t) => t.id === id);
      const ext = target?.file_format === "pdf" || target?.file_path.endsWith(".pdf") ? "pdf" : "docx";
      const blob = new Blob([`Mock template content for ${target?.name ?? fallbackFilename}`], {
        type: ext === "pdf" ? "application/pdf" : "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
      });
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = fallbackFilename;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      URL.revokeObjectURL(url);
      return;
    }

    const doFetch = async () =>
      fetch(`${API_BASE_URL}/api/v1/admin/templates/${id}/download`, {
        method: "GET",
        credentials: "include",
        headers: accessToken ? { Authorization: `Bearer ${accessToken}` } : {},
      });

    let res: Response;
    try {
      res = await doFetch();
    } catch {
      throw new ApiClientError(0, {
        code: "NETWORK_ERROR",
        message: "Sunucuya ulaşılamıyor. Bağlantınızı kontrol edip tekrar deneyin.",
      });
    }
    if (res.status === 401) {
      const outcome = await tryRefreshAccessToken();
      if (outcome.ok) {
        res = await doFetch();
      } else if (outcome.reason === "transient") {
        throw new ApiClientError(outcome.status, {
          code: "SERVER_UNREACHABLE",
          message: outcome.message,
        });
      }
    }
    if (!res.ok) {
      const envelope = await parseErrorEnvelope(res, "Şablon indirilemedi.");
      throw new ApiClientError(res.status, envelope);
    }

    const blob = await res.blob();
    const contentDisposition = res.headers.get("Content-Disposition") ?? "";
    const match = /filename="?([^"]+)"?/i.exec(contentDisposition);
    const filename = match?.[1] || fallbackFilename;
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = filename;
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    URL.revokeObjectURL(url);
  },

  // RAG sources & jobs
  async listRagSources(includeArchived = false): Promise<RagSourceRecord[]> {
    if (USE_MOCK) {
      return includeArchived
        ? [...mockStore.ragSources]
        : mockStore.ragSources.filter((s) => s.status === "ACTIVE" && !s.archived_at);
    }
    const qs = includeArchived ? "?include_archived=true" : "";
    return request<RagSourceRecord[]>(`/api/v1/admin/rag/sources${qs}`);
  },

  async getRagSourceDetail(id: string): Promise<RagSourceRecord> {
    if (USE_MOCK) {
      const found = mockStore.ragSources.find((s) => s.id === id);
      if (!found) {
        throw new ApiClientError(404, { code: "RAG_SOURCE_NOT_FOUND", message: "RAG kaynağı bulunamadı." });
      }
      return { ...found };
    }
    return request<RagSourceRecord>(`/api/v1/admin/rag/sources/${id}`);
  },

  async createRagSource(payload: {
    source_title: string;
    source_url: string;
    source_type: "DIRECTIVE" | "COMMITTEE_RULE" | "FAQ";
    priority: 1 | 2 | 3;
    published_at: string;
    source_version: string;
    raw_content: string;
  }): Promise<RagSourceRecord> {
    if (USE_MOCK) {
      const src: RagSourceRecord = {
        id: `src-${Date.now()}`,
        ...payload,
        content_hash: `sha256-${Date.now()}`,
        status: "ACTIVE",
        uploaded_by: mockStore.admin.email,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
        archived_at: null,
      };
      mockStore.ragSources.unshift(src);
      return src;
    }
    return request<RagSourceRecord>("/api/v1/admin/rag/sources", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async archiveRagSource(id: string): Promise<RagSourceRecord> {
    if (USE_MOCK) {
      const target = mockStore.ragSources.find((s) => s.id === id);
      if (!target) {
        throw new ApiClientError(404, { code: "RAG_SOURCE_NOT_FOUND", message: "Kaynak bulunamadı." });
      }
      target.status = "ARCHIVED";
      target.archived_at = new Date().toISOString();
      return { ...target };
    }
    return request<RagSourceRecord>(`/api/v1/admin/rag/sources/${id}`, { method: "DELETE" });
  },

  async listRagJobs(): Promise<RagReindexJobRecord[]> {
    if (USE_MOCK) return [...mockStore.ragJobs];
    return request<RagReindexJobRecord[]>("/api/v1/admin/rag/reindex");
  },

  async enqueueRagReindex(sourceIds?: string[]): Promise<RagReindexJobRecord> {
    if (USE_MOCK) {
      const active = mockStore.ragJobs.find((j) => j.status === "QUEUED" || j.status === "RUNNING");
      if (active) {
        throw new ApiClientError(409, {
          code: "RAG_REINDEX_ALREADY_ACTIVE",
          message: "Aktif bir reindex işi zaten kuyrukta veya çalışıyor.",
        });
      }
      const activeCount = mockStore.ragSources.filter((s) => s.status === "ACTIVE").length;
      const job: RagReindexJobRecord = {
        id: `job-${Date.now()}`,
        status: "RUNNING",
        requested_by: mockStore.admin.email,
        requested_at: new Date().toISOString(),
        started_at: new Date().toISOString(),
        completed_at: null,
        source_scope_json: sourceIds?.length ? { scope: "SELECTED", source_ids: sourceIds } : { scope: "ALL_ACTIVE" },
        total_items: activeCount,
        processed_items: 1,
        attempt_count: 1,
        worker_id: "rag-worker-mock",
        heartbeat_at: new Date().toISOString(),
        lease_expires_at: new Date(Date.now() + 60_000).toISOString(),
        error_code: null,
        error_summary: null,
        result_summary: null,
      };
      mockStore.ragJobs.unshift(job);
      setTimeout(() => {
        job.status = "SUCCEEDED";
        job.processed_items = activeCount;
        job.completed_at = new Date().toISOString();
        job.heartbeat_at = job.completed_at;
        job.result_summary = { indexed_sources: activeCount, indexed_chunks: activeCount * 10 };
      }, 1500);
      return job;
    }
    return request<RagReindexJobRecord>("/api/v1/admin/rag/reindex", {
      method: "POST",
      body: JSON.stringify(sourceIds?.length ? { source_ids: sourceIds } : {}),
    });
  },

  async syncRagSourceUrl(
    preset: "staj_sss" | "staj_ilkeleri"
  ): Promise<RagUrlSyncResponse> {
    if (USE_MOCK) {
      const targetId = preset === "staj_sss" ? "src-erciyes-ym-sss" : "src-erciyes-ym-ilkeleri";
      const existing = mockStore.ragSources.find((s) => s.id === targetId);
      const source: RagSourceRecord =
        existing ??
        mockStore.ragSources[0];
      return {
        source,
        changed: false,
        parsed_items: preset === "staj_sss" ? 49 : 14,
        reindex_job: null,
      };
    }
    return request<RagUrlSyncResponse>("/api/v1/admin/rag/sources/sync-url", {
      method: "POST",
      body: JSON.stringify({ preset, auto_reindex: true }),
    });
  },

  async askAssistant(question: string): Promise<AssistantAskResponse> {
    if (USE_MOCK) return mockStore.mockAskAssistant(question);
    return request<AssistantAskResponse>("/api/v1/assistant/ask", {
      method: "POST",
      body: JSON.stringify({ question }),
    });
  },
};
