import { afterEach, expect, it, vi } from "vitest";
import { adminFetch, AdminAuthError, AdminPermissionError, AdminLockedError, setOnSignedOut } from "./adminApi";

afterEach(() => { vi.unstubAllGlobals(); setOnSignedOut(() => {}); });
it("uses the admin origin cookie, JSON and no cache or bearer header", async () => {
  let request: { path: string; init?: RequestInit } | undefined;
  vi.stubGlobal("fetch", async (path: string, init?: RequestInit) => {
    request = { path, init };
    return new Response(JSON.stringify({ ok: true }));
  });
  expect(await adminFetch("/auth/email/request", { method: "POST", body: JSON.stringify({ email: "alpha@example.test" }), headers: { Authorization: "Bearer synthetic", "X-Test": "yes" }, credentials: "include", cache: "force-cache" })).toEqual({ ok: true });
  expect(request?.path).toBe("/admin/api/auth/email/request");
  expect(request?.init?.credentials).toBe("same-origin");
  expect(request?.init?.cache).toBe("no-store");
  const headers = new Headers(request?.init?.headers);
  expect(headers.has("Authorization")).toBe(false);
  expect(headers.get("Content-Type")).toBe("application/json");
  expect(headers.get("X-Test")).toBe("yes");
});
it("signs out on 401", async () => {
  let signedOut = false;
  setOnSignedOut(() => { signedOut = true; });
  vi.stubGlobal("fetch", async () => new Response(null, { status: 401 }));
  await expect(adminFetch("/me")).rejects.toBeInstanceOf(AdminAuthError);
  expect(signedOut).toBe(true);
});
it.each([423, 429])("exposes retry seconds on lock status %s", async status => {
  vi.stubGlobal("fetch", async () => new Response(null, { status, headers: { "Retry-After": "900" } }));
  await expect(adminFetch("/auth/email/verify")).rejects.toMatchObject({ retryAfterSeconds: 900 });
  await expect(adminFetch("/auth/email/verify")).rejects.toBeInstanceOf(AdminLockedError);
});
it("distinguishes permission errors", async () => {
  vi.stubGlobal("fetch", async () => new Response(null, { status: 403 }));
  await expect(adminFetch("/admins")).rejects.toBeInstanceOf(AdminPermissionError);
});
it("accepts an empty successful response", async () => {
  vi.stubGlobal("fetch", async () => new Response(null, { status: 204 }));
  await expect(adminFetch<void>("/sign-out", { method: "POST" })).resolves.toBeUndefined();
});
it("rejects paths outside the admin API", async () => {
  await expect(adminFetch("https://example.test/me")).rejects.toThrow();
  await expect(adminFetch("/../auth/me")).rejects.toThrow();
});
