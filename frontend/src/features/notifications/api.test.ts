import { afterEach, describe, expect, it, vi } from "vitest";
import { API_BASE_URL, ApiError } from "../../lib/apiClient";
import { getPreferences, getReminderSettings, getUnreadCount, listNotifications, markAllRead, markRead, putPreferences, putReminderMember } from "./api";
import { fxBellFour, fxReminderMembers, fxSettings } from "./fixtures";

vi.mock("../auth/session", () => ({ getToken: () => "nt-token" }));
afterEach(() => vi.unstubAllGlobals());
const json = (body: unknown) => new Response(JSON.stringify(body));

describe("notification API contracts", () => {
  it("encodes filters, including false, and sends the session bearer", async () => {
    const fetcher = vi.fn().mockResolvedValue(json(fxBellFour));
    vi.stubGlobal("fetch", fetcher);
    expect(await listNotifications({ unread: false, kind: "report & ready", limit: 4 })).toEqual(fxBellFour);
    const [url, init] = fetcher.mock.calls[0];
    expect(url).toBe(`${API_BASE_URL}/notifications?unread=false&kind=report+%26+ready&limit=4`);
    expect(new Headers(init.headers).get("Authorization")).toBe("Bearer nt-token");
  });
  it("omits undefined filters and does not reuse stale unread responses", async () => {
    const fetcher = vi.fn().mockResolvedValueOnce(json(fxBellFour)).mockResolvedValueOnce(json({ count: 2 })).mockResolvedValueOnce(json({ count: 0 }));
    vi.stubGlobal("fetch", fetcher);
    await listNotifications({});
    expect(fetcher.mock.calls[0][0]).toBe(`${API_BASE_URL}/notifications`);
    expect(await getUnreadCount()).toEqual({ count: 2 });
    expect(await getUnreadCount()).toEqual({ count: 0 });
    expect(fetcher.mock.calls[1][0]).toBe(`${API_BASE_URL}/notifications/unread-count`);
  });
  it("posts read mutations without trying to parse a 204 body", async () => {
    const fetcher = vi.fn().mockImplementation(() => Promise.resolve(new Response(null, { status: 204 })));
    vi.stubGlobal("fetch", fetcher);
    await expect(markRead("id/with space")).resolves.toBeUndefined();
    await expect(markAllRead()).resolves.toBeUndefined();
    expect(fetcher.mock.calls.map(([url, init]) => [url, init.method])).toEqual([
      [`${API_BASE_URL}/notifications/id%2Fwith%20space/read`, "POST"],
      [`${API_BASE_URL}/notifications/read-all`, "POST"],
    ]);
  });
  it("gets preferences and sends only the supplied kind or snooze patch", async () => {
    const fetcher = vi.fn().mockImplementation(() => Promise.resolve(json(fxSettings)));
    vi.stubGlobal("fetch", fetcher);
    expect(await getPreferences()).toEqual(fxSettings);
    const patch = { kinds: [{ ...fxSettings.kinds[0], email: false }] };
    expect(await putPreferences(patch)).toEqual(fxSettings);
    await putPreferences({ snooze_until: "2026-12-10" });
    expect(fetcher.mock.calls[0][0]).toBe(`${API_BASE_URL}/notifications/preferences`);
    expect(fetcher.mock.calls[1][1].method).toBe("PUT");
    expect(JSON.parse(fetcher.mock.calls[1][1].body)).toEqual(patch);
    expect(new Headers(fetcher.mock.calls[1][1].headers).get("Content-Type")).toBe("application/json");
    expect(JSON.parse(fetcher.mock.calls[2][1].body)).toEqual({ snooze_until: "2026-12-10" });
  });
  it("loads reminder members and puts the member toggle on its own route", async () => {
    const fetcher = vi.fn().mockResolvedValueOnce(json(fxReminderMembers)).mockResolvedValueOnce(new Response(null, { status: 204 }));
    vi.stubGlobal("fetch", fetcher);
    expect(await getReminderSettings()).toEqual(fxReminderMembers);
    await putReminderMember("member/one", { on: false });
    expect(fetcher.mock.calls[0][0]).toBe(`${API_BASE_URL}/reminders/settings`);
    expect(fetcher.mock.calls[1][0]).toBe(`${API_BASE_URL}/reminders/members/member%2Fone`);
    expect(fetcher.mock.calls[1][1].method).toBe("PUT");
    expect(JSON.parse(fetcher.mock.calls[1][1].body)).toEqual({ on: false });
  });
  it("preserves API failures instead of treating them as empty data", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify({ detail: "Unavailable" }), { status: 503 })));
    await expect(listNotifications({})).rejects.toBeInstanceOf(ApiError);
    await expect(putPreferences({ snooze_until: null })).rejects.toMatchObject({ status: 503 });
  });
});
