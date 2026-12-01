import { useEffect, useRef } from "react";
import type { ReactNode } from "react";
import { invalidateApiCache } from "@/lib/apiClient";
import { AddContactDrawer } from "@/features/contacts/AddContactDrawer";
import { ContactsPage } from "@/features/contacts/ContactsPage";
import {
  fxContacts,
  fxDrawerAmfiDown,
  fxDrawerBank,
  fxDrawerDistributor,
  fxDrawerRia,
  fxEmpty,
  fxFundHouses,
} from "@/features/contacts/fixtures/contactsFixtures";
import type { FidelityCase } from "../types";
import { withApp } from "../withApp";

type StubRoute = { match: (url: string, method: string) => boolean; body: unknown };

function FetchStub({ routes, children }: { routes: readonly StubRoute[]; children: ReactNode }) {
  const installed = useRef(false);
  if (!installed.current) {
    installed.current = true;
    invalidateApiCache();
    window.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = typeof input === "string" ? input : input instanceof URL ? input.toString() : input.url;
      const method = (init?.method ?? "GET").toUpperCase();
      const hit = routes.find((r) => r.match(url, method));
      if (hit) {
        return new Response(JSON.stringify(hit.body), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        });
      }
      return new Response("{}", { status: 200, headers: { "Content-Type": "application/json" } });
    };
  }
  return <>{children}</>;
}

const defaultRoutes: StubRoute[] = [
  { match: (u, m) => m === "GET" && u.includes("/contacts/suggestions"), body: fxContacts.suggestions },
  { match: (u, m) => m === "GET" && /\/contacts(\?|$)/.test(u), body: fxContacts.contacts },
  { match: (u, m) => m === "GET" && u.includes("/contacts/fund-houses"), body: fxFundHouses },
  { match: (u, m) => m === "POST" && u.includes("/contacts/from-arn/ARN-112233"), body: fxDrawerDistributor.draft },
  { match: (u, m) => m === "POST" && u.includes("/contacts/from-arn/ARN-445566"), body: fxDrawerAmfiDown.draft },
  { match: (u, m) => m === "GET" && u.includes("/contacts/lookup"), body: fxDrawerRia.lookup },
  { match: (u, m) => m === "GET" && u.includes("/escalation-directory"), body: fxDrawerBank.banks },
];

function RiaLookupDrawer() {
  useEffect(() => {
    const input = document.querySelector<HTMLInputElement>('[data-testid="mf-c-field-reg"] input');
    if (input) {
      input.focus();
      input.blur();
    }
  }, []);

  return (
    <AddContactDrawer
      initialRole="ria"
      initialDraft={fxDrawerRia.draft}
      onClose={() => {}}
      onSaved={() => {}}
    />
  );
}

export const cases: FidelityCase[] = [
  {
    id: "C/01",
    set: "C",
    state: 1,
    render: () =>
      withApp(
        <FetchStub routes={defaultRoutes}>
          <ContactsPage />
        </FetchStub>,
        { path: "/contacts" },
      ),
  },
  {
    id: "C/02",
    set: "C",
    state: 2,
    render: () =>
      withApp(
        <FetchStub
          routes={[
            { match: (u, m) => m === "GET" && u.includes("/contacts/suggestions"), body: fxEmpty.suggestions },
            { match: (u, m) => m === "GET" && /\/contacts(\?|$)/.test(u), body: fxEmpty.contacts },
          ]}
        >
          <ContactsPage />
        </FetchStub>,
        { path: "/contacts" },
      ),
  },
  {
    id: "C/03",
    set: "C",
    state: 3,
    clicks: ['[data-testid="mf-c-suggestion-add"]'],
    render: () =>
      withApp(
        <FetchStub routes={defaultRoutes}>
          <ContactsPage />
        </FetchStub>,
        { path: "/contacts" },
      ),
  },
  {
    id: "C/04",
    set: "C",
    state: 4,
    render: () =>
      withApp(
        <FetchStub routes={defaultRoutes}>
          <ContactsPage />
          <RiaLookupDrawer />
        </FetchStub>,
        { path: "/contacts" },
      ),
  },
  {
    id: "C/05",
    set: "C",
    state: 5,
    render: () =>
      withApp(
        <FetchStub routes={defaultRoutes}>
          <ContactsPage />
          <AddContactDrawer
            initialRole="bank_rm"
            initialDraft={fxDrawerBank.draft}
            onClose={() => {}}
            onSaved={() => {}}
          />
        </FetchStub>,
        { path: "/contacts" },
      ),
  },
  {
    id: "C/06",
    set: "C",
    state: 6,
    clicks: ['[data-testid="mf-c-suggestion-add"]'],
    render: () =>
      withApp(
        <FetchStub
          routes={[
            { match: (u, m) => m === "GET" && u.includes("/contacts/suggestions"), body: [fxDrawerAmfiDown.suggestion] },
            { match: (u, m) => m === "GET" && /\/contacts(\?|$)/.test(u), body: fxEmpty.contacts },
            { match: (u, m) => m === "POST" && u.includes("/contacts/from-arn/ARN-445566"), body: fxDrawerAmfiDown.draft },
          ]}
        >
          <ContactsPage />
        </FetchStub>,
        { path: "/contacts" },
      ),
  },
  {
    id: "C/07",
    set: "C",
    state: 7,
    render: () =>
      withApp(
        <FetchStub routes={defaultRoutes}>
          <ContactsPage />
        </FetchStub>,
        { path: "/contacts?view=fund-houses" },
      ),
  },
];
