import { BellButton } from "@/features/notifications/BellButton";
import { NotificationsPage } from "@/features/notifications/NotificationsPage";
import { fxBellFour, fxPageFive } from "@/features/notifications/fixtures";
import type { NotificationItem } from "@/features/notifications/types";
import { invalidateApiCache } from "@/lib/apiClient";
import type { FidelityCase } from "../types";
import { withApp } from "../withApp";

function installNotificationFetchStub(items: NotificationItem[], unreadCount: number): void {
  invalidateApiCache();
  window.fetch = async (input: RequestInfo | URL) => {
    const url = typeof input === "string" ? input : input instanceof URL ? input.toString() : input.url;
    if (url.includes("/notifications/unread-count")) {
      return new Response(JSON.stringify({ count: unreadCount }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    }
    if (url.includes("/notifications/read-all") || url.includes("/read")) {
      return new Response(null, { status: 204 });
    }
    if (url.includes("/notifications")) {
      return new Response(JSON.stringify(structuredClone(items)), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    }
    return new Response(JSON.stringify({}), {
      status: 200,
      headers: { "Content-Type": "application/json" },
    });
  };
}

export const cases: FidelityCase[] = [
  {
    id: "NT/01",
    set: "NT",
    state: 1,
    clicks: ['[data-testid="mf-nt-bell"]'],
    render: () => {
      installNotificationFetchStub(fxBellFour, 2);
      return withApp(
        <div className="flex justify-end p-6">
          <BellButton />
        </div>,
        { path: "/home" },
      );
    },
  },
  {
    id: "NT/02",
    set: "NT",
    state: 2,
    render: () => {
      installNotificationFetchStub(fxPageFive, 2);
      return withApp(<NotificationsPage />, { path: "/notifications" });
    },
  },
];
