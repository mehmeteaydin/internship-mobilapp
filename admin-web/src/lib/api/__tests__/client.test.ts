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
});
