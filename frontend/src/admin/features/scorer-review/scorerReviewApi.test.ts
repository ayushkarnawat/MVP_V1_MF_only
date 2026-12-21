import { afterEach, expect, it, vi } from "vitest";
import { AdminAuthError, AdminLockedError, AdminPermissionError, AdminRequestError, setOnSignedOut } from "../../lib/adminApi";
import { heldMockup } from "./fixtures";
import { fetchHeld, keepHeld, publishHeld } from "./scorerReviewApi";

afterEach(() => { vi.unstubAllGlobals(); setOnSignedOut(() => {}); });

it("fetches the held payload without changing decimal strings or nullable fields", async () => {
  const payload = { as_of: null, rows: [{ ...heldMockup.rows[0], old_score: null, old_band: null }] };
  const fetch = vi.fn(async (_url: string, _init?: RequestInit) => new Response(JSON.stringify(payload)));
  vi.stubGlobal("fetch", fetch);
  await expect(fetchHeld()).resolves.toEqual(payload);
  expect(fetch).toHaveBeenCalledTimes(1);
  const [url, init] = fetch.mock.calls[0];
  expect(url).toBe("/admin/api/scorer-v2/held");
  expect(init?.method ?? "GET").toBe("GET");
  expect(init?.body).toBeUndefined();
  expect(init?.credentials).toBe("same-origin");
  expect(init?.cache).toBe("no-store");
  expect(new Headers(init?.headers).get("Accept")).toBe("application/json");
});

it.each([
  ["publish", publishHeld], ["keep", keepHeld],
] as const)("posts the exact %s body and returns the changed count", async (action, call) => {
  const fetch = vi.fn(async (_url: string, _init?: RequestInit) => new Response(JSON.stringify({ changed: 2 })));
  vi.stubGlobal("fetch", fetch);
  const body = { as_of: heldMockup.as_of, scheme_ids: heldMockup.rows.slice(0, 2).map(row => row.scheme_id), reason: "Synthetic review complete" };
  await expect(call(body)).resolves.toEqual({ changed: 2 });
  expect(fetch).toHaveBeenCalledTimes(1);
  const [url, init] = fetch.mock.calls[0];
  expect(url).toBe(`/admin/api/scorer-v2/${action}`);
  expect(init?.method).toBe("POST");
  expect(JSON.parse(String(init?.body))).toEqual(body);
  expect(new Headers(init?.headers).get("Content-Type")).toBe("application/json");
});

it.each([fetchHeld, () => publishHeld({ as_of: heldMockup.as_of, scheme_ids: [], reason: "Checked" }), () => keepHeld({ as_of: heldMockup.as_of, scheme_ids: [], reason: "Checked" })])("preserves Admin error mapping for each adapter", async call => {
  const signedOut = vi.fn();
  setOnSignedOut(signedOut);
  vi.stubGlobal("fetch", async () => new Response(null, { status: 401 }));
  await expect(call()).rejects.toBeInstanceOf(AdminAuthError);
  expect(signedOut).toHaveBeenCalledTimes(1);
  vi.stubGlobal("fetch", async () => new Response(JSON.stringify({ detail: "Owner only" }), { status: 403 }));
  await expect(call()).rejects.toBeInstanceOf(AdminPermissionError);
  await expect(call()).rejects.toMatchObject({ detail: "Owner only" });
  vi.stubGlobal("fetch", async () => new Response(JSON.stringify({ detail: "Month changed" }), { status: 409 }));
  await expect(call()).rejects.toBeInstanceOf(AdminRequestError);
  await expect(call()).rejects.toMatchObject({ status: 409, detail: "Month changed" });
  for (const status of [423, 429]) {
    vi.stubGlobal("fetch", async () => new Response(null, { status, headers: { "Retry-After": "60" } }));
    await expect(call()).rejects.toBeInstanceOf(AdminLockedError);
    await expect(call()).rejects.toMatchObject({ retryAfterSeconds: 60 });
  }
  vi.stubGlobal("fetch", async () => { throw new TypeError("Synthetic offline"); });
  await expect(call()).rejects.toThrow("Synthetic offline");
});
