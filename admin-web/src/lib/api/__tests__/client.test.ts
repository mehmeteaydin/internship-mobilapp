import { afterEach, describe, expect, it, vi } from "vitest";

describe("adminApi client ErrorEnvelope and refresh mutex", () => {
  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllEnvs();
    vi.unstubAllGlobals();
    vi.resetModules();
  });

  it("parseErrorEnvelope supports flat ErrorEnvelope, detail wrapper, string detail, and non-JSON", async () => {
    vi.stubEnv("VITE_USE_MOCK_API", "false");
    const { parseErrorEnvelope } = await import("../client");

    const flatRes = new Response(
      JSON.stringify({
        code: "TEMPLATE_NOT_FILLABLE",
        message: "Bu belge statiktir.",
        request_id: "req-1",
      }),
      { status: 422, headers: { "Content-Type": "application/json" } }
    );
    expect(await parseErrorEnvelope(flatRes, "Fallback")).toEqual({
      code: "TEMPLATE_NOT_FILLABLE",
      message: "Bu belge statiktir.",
      request_id: "req-1",
    });

    const detailObjRes = new Response(
      JSON.stringify({
        detail: { code: "RAG_REINDEX_ALREADY_ACTIVE", message: "Aktif iş var." },
      }),
      { status: 409, headers: { "Content-Type": "application/json" } }
    );
    expect(await parseErrorEnvelope(detailObjRes, "Fallback")).toEqual({
      code: "RAG_REINDEX_ALREADY_ACTIVE",
      message: "Aktif iş var.",
    });

    const detailStrRes = new Response(JSON.stringify({ detail: "Yetkisiz erişim" }), {
      status: 403,
      headers: { "Content-Type": "application/json" },
    });
    expect(await parseErrorEnvelope(detailStrRes, "Fallback")).toEqual({
      code: "HTTP_403",
      message: "Yetkisiz erişim",
    });

    const htmlRes = new Response("<html>502 Bad Gateway</html>", {
      status: 502,
      statusText: "Bad Gateway",
    });
    expect(await parseErrorEnvelope(htmlRes, "Fallback")).toEqual({
      code: "HTTP_502",
      message: "Bad Gateway",
    });
  });

  it("deduplicates concurrent 401 refreshes with a single-flight mutex", async () => {
    vi.stubEnv("VITE_USE_MOCK_API", "false");
    const { adminApi, setAccessToken } = await import("../client");
    setAccessToken("expired-token");

    let refreshCalls = 0;
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url.endsWith("/api/v1/admin/auth/refresh")) {
        refreshCalls += 1;
        await new Promise((r) => setTimeout(r, 25));
        return new Response(JSON.stringify({ access_token: "fresh-token" }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        });
      }
      const auth = new Headers(init?.headers).get("Authorization");
      if (auth === "Bearer fresh-token") {
        return new Response(JSON.stringify([]), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        });
      }
      return new Response(JSON.stringify({ code: "UNAUTHORIZED", message: "expired" }), {
        status: 401,
        headers: { "Content-Type": "application/json" },
      });
    });
    vi.stubGlobal("fetch", fetchMock);

    const results = await Promise.all([
      adminApi.listRuleSets(),
      adminApi.listCourseAliases(),
      adminApi.listTemplates(),
    ]);
    expect(results).toEqual([[], [], []]);
    expect(refreshCalls).toBe(1);
  });

  it("invokes unauthorizedHandler when refresh fails", async () => {
    vi.stubEnv("VITE_USE_MOCK_API", "false");
    const { adminApi, getAccessToken, setAccessToken, setUnauthorizedHandler } = await import(
      "../client"
    );
    const onUnauthorized = vi.fn();
    setUnauthorizedHandler(onUnauthorized);
    setAccessToken("expired-token");

    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        new Response(JSON.stringify({ code: "UNAUTHORIZED", message: "expired" }), {
          status: 401,
          headers: { "Content-Type": "application/json" },
        })
      )
    );

    await expect(adminApi.me()).rejects.toThrow();
    expect(onUnauthorized).toHaveBeenCalledTimes(1);
    expect(getAccessToken()).toBeNull();
  });

  it("retries refresh on 429 using Retry-After and succeeds without dropping session", async () => {
    vi.stubEnv("VITE_USE_MOCK_API", "false");
    const mod = await import("../client");
    const delays: number[] = [];
    mod.setRefreshSleepForTests(async (ms) => {
      delays.push(ms);
    });
    const onUnauthorized = vi.fn();
    const onTransient = vi.fn();
    mod.setUnauthorizedHandler(onUnauthorized);
    mod.setTransientErrorHandler(onTransient);
    mod.setAccessToken("expired-token");

    let refreshCalls = 0;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input);
        if (url.endsWith("/api/v1/admin/auth/refresh")) {
          refreshCalls += 1;
          if (refreshCalls === 1) {
            return new Response(JSON.stringify({ code: "RATE_LIMITED", message: "Too many" }), {
              status: 429,
              headers: { "Content-Type": "application/json", "Retry-After": "2" },
            });
          }
          return new Response(JSON.stringify({ access_token: "fresh-token" }), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          });
        }
        const auth = new Headers(init?.headers).get("Authorization");
        if (auth === "Bearer fresh-token") {
          return new Response(JSON.stringify([]), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          });
        }
        return new Response(JSON.stringify({ code: "UNAUTHORIZED", message: "expired" }), {
          status: 401,
          headers: { "Content-Type": "application/json" },
        });
      })
    );

    const res = await mod.adminApi.listRuleSets();
    expect(res).toEqual([]);
    expect(refreshCalls).toBe(2);
    expect(delays).toEqual([2000]);
    expect(onUnauthorized).not.toHaveBeenCalled();
    expect(mod.getAccessToken()).toBe("fresh-token");
  });

  it("preserves session and reports transient error after 3 consecutive 429 refresh responses", async () => {
    vi.stubEnv("VITE_USE_MOCK_API", "false");
    const mod = await import("../client");
    const delays: number[] = [];
    mod.setRefreshSleepForTests(async (ms) => {
      delays.push(ms);
    });
    const onUnauthorized = vi.fn();
    const onTransient = vi.fn();
    mod.setUnauthorizedHandler(onUnauthorized);
    mod.setTransientErrorHandler(onTransient);
    mod.setAccessToken("existing-token");

    let refreshCalls = 0;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.endsWith("/api/v1/admin/auth/refresh")) {
          refreshCalls += 1;
          return new Response(JSON.stringify({ code: "RATE_LIMITED", message: "Too many" }), {
            status: 429,
            headers: { "Content-Type": "application/json", "Retry-After": "1" },
          });
        }
        return new Response(JSON.stringify({ code: "UNAUTHORIZED", message: "expired" }), {
          status: 401,
          headers: { "Content-Type": "application/json" },
        });
      })
    );

    await expect(mod.adminApi.listRuleSets()).rejects.toMatchObject({
      envelope: expect.objectContaining({ code: "SERVER_UNREACHABLE" }),
    });
    expect(refreshCalls).toBe(3);
    expect(delays).toEqual([1000, 1000]);
    expect(onUnauthorized).not.toHaveBeenCalled();
    expect(mod.getAccessToken()).toBe("existing-token");
    expect(onTransient).toHaveBeenCalledWith(expect.any(String));
  });

  it("retries 500 on refresh with increasing backoff up to 3 attempts without logging out", async () => {
    vi.stubEnv("VITE_USE_MOCK_API", "false");
    const mod = await import("../client");
    const delays: number[] = [];
    mod.setRefreshSleepForTests(async (ms) => {
      delays.push(ms);
    });
    const onUnauthorized = vi.fn();
    const onTransient = vi.fn();
    mod.setUnauthorizedHandler(onUnauthorized);
    mod.setTransientErrorHandler(onTransient);
    mod.setAccessToken("existing-token");

    let refreshCalls = 0;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        if (String(input).endsWith("/api/v1/admin/auth/refresh")) {
          refreshCalls += 1;
          return new Response("Internal Server Error", { status: 500 });
        }
        return new Response(JSON.stringify({ code: "UNAUTHORIZED", message: "expired" }), {
          status: 401,
          headers: { "Content-Type": "application/json" },
        });
      })
    );

    await expect(mod.adminApi.listRuleSets()).rejects.toMatchObject({
      envelope: expect.objectContaining({ code: "SERVER_UNREACHABLE" }),
    });
    expect(refreshCalls).toBe(3);
    expect(delays.length).toBe(2);
    expect(delays[1]).toBeGreaterThan(delays[0]);
    expect(onUnauthorized).not.toHaveBeenCalled();
    expect(mod.getAccessToken()).toBe("existing-token");
    expect(onTransient).toHaveBeenCalledWith(expect.any(String));
  });

  it("retries network errors on refresh with increasing backoff up to 3 attempts without logging out", async () => {
    vi.stubEnv("VITE_USE_MOCK_API", "false");
    const mod = await import("../client");
    const delays: number[] = [];
    mod.setRefreshSleepForTests(async (ms) => {
      delays.push(ms);
    });
    const onUnauthorized = vi.fn();
    const onTransient = vi.fn();
    mod.setUnauthorizedHandler(onUnauthorized);
    mod.setTransientErrorHandler(onTransient);
    mod.setAccessToken("existing-token");

    let refreshCalls = 0;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        if (String(input).endsWith("/api/v1/admin/auth/refresh")) {
          refreshCalls += 1;
          throw new TypeError("Failed to fetch");
        }
        return new Response(JSON.stringify({ code: "UNAUTHORIZED", message: "expired" }), {
          status: 401,
          headers: { "Content-Type": "application/json" },
        });
      })
    );

    await expect(mod.adminApi.listRuleSets()).rejects.toMatchObject({
      envelope: expect.objectContaining({ code: "SERVER_UNREACHABLE" }),
    });
    expect(refreshCalls).toBe(3);
    expect(delays.length).toBe(2);
    expect(delays[1]).toBeGreaterThan(delays[0]);
    expect(onUnauthorized).not.toHaveBeenCalled();
    expect(mod.getAccessToken()).toBe("existing-token");
    expect(onTransient).toHaveBeenCalledWith(expect.any(String));
  });

  it.each([401, 403])("immediately logs out without retry when refresh returns %i", async (status) => {
    vi.stubEnv("VITE_USE_MOCK_API", "false");
    const mod = await import("../client");
    const onUnauthorized = vi.fn();
    mod.setUnauthorizedHandler(onUnauthorized);
    mod.setAccessToken("expired-token");

    let refreshCalls = 0;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        if (String(input).endsWith("/api/v1/admin/auth/refresh")) {
          refreshCalls += 1;
          return new Response(JSON.stringify({ code: "FORBIDDEN", message: "denied" }), {
            status,
            headers: { "Content-Type": "application/json" },
          });
        }
        return new Response(JSON.stringify({ code: "UNAUTHORIZED", message: "expired" }), {
          status: 401,
          headers: { "Content-Type": "application/json" },
        });
      })
    );

    await expect(mod.adminApi.listRuleSets()).rejects.toThrow();
    expect(refreshCalls).toBe(1);
    expect(onUnauthorized).toHaveBeenCalledTimes(1);
    expect(mod.getAccessToken()).toBeNull();
  });

  it("keeps single-flight mutex when concurrent 401 requests trigger a retried refresh", async () => {
    vi.stubEnv("VITE_USE_MOCK_API", "false");
    const mod = await import("../client");
    mod.setRefreshSleepForTests(async () => {});
    mod.setAccessToken("expired-token");

    let refreshCalls = 0;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        if (String(input).endsWith("/api/v1/admin/auth/refresh")) {
          refreshCalls += 1;
          await new Promise((r) => setTimeout(r, 15));
          if (refreshCalls === 1) {
            return new Response("Unavailable", { status: 503 });
          }
          return new Response(JSON.stringify({ access_token: "fresh-token" }), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          });
        }
        const auth = new Headers(init?.headers).get("Authorization");
        if (auth === "Bearer fresh-token") {
          return new Response(JSON.stringify([]), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          });
        }
        return new Response(JSON.stringify({ code: "UNAUTHORIZED", message: "expired" }), {
          status: 401,
          headers: { "Content-Type": "application/json" },
        });
      })
    );

    const results = await Promise.all([
      mod.adminApi.listRuleSets(),
      mod.adminApi.listCourseAliases(),
      mod.adminApi.listTemplates(),
    ]);
    expect(results).toEqual([[], [], []]);
    expect(refreshCalls).toBe(2);
  });

  it("classifyAuthError separates 401/403 from transient failures", async () => {
    vi.stubEnv("VITE_USE_MOCK_API", "false");
    const { ApiClientError } = await import("../client");
    const { classifyAuthError } = await import("@/features/auth/AuthContext");

    expect(classifyAuthError(new ApiClientError(401, { code: "UNAUTHORIZED", message: "x" }))).toBe(
      "unauthorized"
    );
    expect(classifyAuthError(new ApiClientError(403, { code: "FORBIDDEN", message: "x" }))).toBe(
      "unauthorized"
    );
    expect(classifyAuthError(new ApiClientError(429, { code: "RATE_LIMITED", message: "x" }))).toBe(
      "transient"
    );
    expect(classifyAuthError(new ApiClientError(500, { code: "HTTP_500", message: "x" }))).toBe(
      "transient"
    );
    expect(classifyAuthError(new ApiClientError(503, { code: "SERVER_UNREACHABLE", message: "x" }))).toBe(
      "transient"
    );
    expect(classifyAuthError(new TypeError("Failed to fetch"))).toBe("transient");
  });

  it("publishRuleSet sends approved_by and lock_version in JSON body", async () => {
    vi.stubEnv("VITE_USE_MOCK_API", "false");
    const mod = await import("../client");
    let capturedUrl = "";
    let capturedBody = "";
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        capturedUrl = String(input);
        capturedBody = String(init?.body ?? "");
        return new Response(
          JSON.stringify({ id: "rs-1", version_tag: "v3.2.0", status: "PUBLISHED", lock_version: 4 }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      })
    );

    await mod.adminApi.publishRuleSet("rs-1", "Karar No: 2026/12", 3);
    expect(capturedUrl).toContain("/api/v1/admin/rules/rs-1/publish");
    expect(JSON.parse(capturedBody)).toEqual({
      approved_by: "Karar No: 2026/12",
      lock_version: 3,
    });
  });

  it("listAuditLogs passes query filters and reads X-Total-Count header", async () => {
    vi.stubEnv("VITE_USE_MOCK_API", "false");
    const mod = await import("../client");
    const requestedUrls: string[] = [];
    const sampleItem = {
      id: "log-1",
      admin_id: "komisyon@erciyes.edu.tr",
      action: "rule_set.published",
      entity_type: "rule_sets",
      entity_id: "rs-1",
      payload_summary: { version_tag: "v3.2.0", approved_by: "Karar No: 2026/12" },
      created_at: "2026-12-29T10:00:00Z",
    };

    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        requestedUrls.push(url);
        const headers: Record<string, string> = { "Content-Type": "application/json" };
        if (requestedUrls.length === 1) {
          headers["X-Total-Count"] = "42";
        }
        return new Response(JSON.stringify([sampleItem]), { status: 200, headers });
      })
    );

    const withHeader = await mod.adminApi.listAuditLogs({
      action: "rule_set.published",
      entity_type: "rule_sets",
      from_date: "2026-12-01",
      to_date: "2026-12-31",
      limit: 20,
      offset: 0,
    });
    expect(requestedUrls[0]).toContain(
      "/api/v1/admin/audit-logs?action=rule_set.published&entity_type=rule_sets&from_date=2026-12-01&to_date=2026-12-31&limit=20&offset=0"
    );
    expect(withHeader).toEqual({ items: [sampleItem], total: 42 });

    const withoutHeader = await mod.adminApi.listAuditLogs({ limit: 20, offset: 0 });
    expect(withoutHeader).toEqual({ items: [sampleItem], total: null });
  });
});
