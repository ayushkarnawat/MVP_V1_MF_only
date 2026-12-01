import { useEffect, useRef } from "react";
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

function OpenBellHarness() {
  const wrapRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const btn = wrapRef.current?.querySelector<HTMLButtonElement>('[data-testid="mf-nt-bell"]');
    if (btn && btn.getAttribute("aria-expanded") !== "true") {
      btn.click();
    }
  }, []);

  return (
    <div ref={wrapRef} className="flex justify-end p-6">
      <BellButton />
    </div>
  );
}

export const cases: FidelityCase[] = [
  {
    id: "NT/01",
    set: "NT",
    state: 1,
    render: () => {
      installNotificationFetchStub(fxBellFour, 2);
      return withApp(<OpenBellHarness />, { path: "/home" });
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
