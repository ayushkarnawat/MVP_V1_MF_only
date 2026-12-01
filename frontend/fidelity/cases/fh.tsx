import { useEffect, useRef } from "react";
import { FixDrawer } from "@/features/folio-health/FixDrawer";
import { FolioHealthPage } from "@/features/folio-health/FolioHealthPage";
import {
  fxAllFolios,
  fxAllGood,
  fxContacts,
  fxIssues06,
  fxKycCompare,
  fxMissing,
  fxNeedsAttention,
  fxSubmitted,
  fxUnknown,
} from "@/features/folio-health/fixtures";
import type { FolioHealthOut } from "@/features/folio-health/types";
import { invalidateApiCache } from "@/lib/apiClient";
import type { FidelityCase } from "../types";
import { withApp } from "../withApp";

function installFolioHealthFetchStub(data: FolioHealthOut): void {
  invalidateApiCache();
  window.fetch = async (input: RequestInfo | URL) => {
    const url = typeof input === "string" ? input : input instanceof URL ? input.toString() : input.url;
    if (url.includes("/submitted") || url.includes("/missing/dismiss")) {
      return new Response(null, { status: 204 });
    }
    if (url.includes("/folio-health")) {
      return new Response(JSON.stringify(structuredClone(data)), {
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

function AllFoliosHarness() {
  const wrapRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const seg = wrapRef.current?.querySelector<HTMLButtonElement>('[data-testid="mf-fh-seg-all"]');
    seg?.click();
  }, []);

  return (
    <div ref={wrapRef}>
      <FolioHealthPage mfcLive />
    </div>
  );
}

function WhatWeCheckHarness() {
  const wrapRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const btn = wrapRef.current?.querySelector<HTMLButtonElement>('[data-testid="mf-fh-what-we-check"]');
    btn?.click();
  }, []);

  return (
    <div ref={wrapRef}>
      <FolioHealthPage mfcLive />
    </div>
  );
}

const noop = () => {};

export const cases: FidelityCase[] = [
  {
    id: "06/01",
    set: "06",
    state: 1,
    render: () => {
      installFolioHealthFetchStub(fxIssues06);
      return withApp(<FolioHealthPage mfcLive={false} />, { path: "/profile/folio-health" });
    },
  },
  {
    id: "06/02",
    set: "06",
    state: 2,
    render: () =>
      withApp(
        <FixDrawer
          row={fxNeedsAttention.rows[1]}
          context={{
            memberName: "Asha Sharma",
            fundName: "Crest Mid Cap",
            registrar: "KFintech",
            mfcLive: false,
          }}
          onClose={noop}
        />,
        { path: "/profile/folio-health" },
      ),
  },
  {
    id: "06/03",
    set: "06",
    state: 3,
    render: () => {
      installFolioHealthFetchStub(fxSubmitted);
      return withApp(<FolioHealthPage mfcLive={false} />, { path: "/profile/folio-health" });
    },
  },
  {
    id: "06/04",
    set: "06",
    state: 4,
    render: () => {
      installFolioHealthFetchStub(fxUnknown);
      return withApp(<FolioHealthPage mfcLive={false} />, { path: "/profile/folio-health" });
    },
  },
  {
    id: "06/05",
    set: "06",
    state: 5,
    render: () => {
      installFolioHealthFetchStub(fxAllGood);
      return withApp(<FolioHealthPage mfcLive={false} />, { path: "/profile/folio-health" });
    },
  },
  {
    id: "FH/01",
    set: "FH",
    state: 1,
    render: () => {
      installFolioHealthFetchStub(fxNeedsAttention);
      return withApp(<FolioHealthPage mfcLive />, { path: "/profile/folio-health" });
    },
  },
  {
    id: "FH/02",
    set: "FH",
    state: 2,
    render: () => {
      installFolioHealthFetchStub(fxAllFolios);
      return withApp(<AllFoliosHarness />, { path: "/profile/folio-health" });
    },
  },
  {
    id: "FH/03",
    set: "FH",
    state: 3,
    render: () => {
      installFolioHealthFetchStub(fxContacts);
      return withApp(<FolioHealthPage mfcLive />, { path: "/profile/folio-health" });
    },
  },
  {
    id: "FH/04",
    set: "FH",
    state: 4,
    render: () =>
      withApp(
        <FixDrawer
          row={fxKycCompare.rows[0]}
          context={{
            memberName: "Rahul Sharma",
            fundName: "Evergreen ELSS",
            registrar: "CAMS",
            mfcLive: true,
          }}
          onClose={noop}
        />,
        { path: "/profile/folio-health" },
      ),
  },
  {
    id: "FH/05",
    set: "FH",
    state: 5,
    render: () =>
      withApp(
        <FixDrawer
          row={fxMissing.rows[0]}
          context={{
            memberName: "Asha Sharma",
            fundName: "Beacon Liquid",
            registrar: "CAMS",
            mfcLive: false,
          }}
          onClose={noop}
        />,
        { path: "/profile/folio-health" },
      ),
  },
  {
    id: "FH/06",
    set: "FH",
    state: 6,
    render: () =>
      withApp(
        <FixDrawer
          row={fxNeedsAttention.rows[1]}
          context={{
            memberName: "Asha Sharma",
            fundName: "Crest Mid Cap",
            registrar: "KFintech",
            mfcLive: false,
          }}
          onClose={noop}
        />,
        { path: "/profile/folio-health" },
      ),
  },
  {
    id: "FH/07",
    set: "FH",
    state: 7,
    render: () =>
      withApp(
        <FixDrawer
          row={fxNeedsAttention.rows[1]}
          context={{
            memberName: "Asha Sharma",
            fundName: "Crest Mid Cap",
            registrar: "KFintech",
            mfcLive: true,
          }}
          onClose={noop}
        />,
        { path: "/profile/folio-health" },
      ),
  },
  {
    id: "FH/08",
    set: "FH",
    state: 8,
    render: () => {
      installFolioHealthFetchStub(fxUnknown);
      return withApp(<WhatWeCheckHarness />, { path: "/profile/folio-health" });
    },
  },
];
