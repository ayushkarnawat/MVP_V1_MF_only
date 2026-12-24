import { cleanup, render, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { RootEntry } from "./main";
import { UnifolioLogo, UnifolioRingMark } from "./components/UnifolioLogo";
import { setTokenOverride } from "./features/auth/session";
import { invalidateApiCache } from "./lib/apiClient";
import { analyticsStore } from "./features/mutual-funds/data/analyticsStore";
import { analyticsMfC } from "./features/mutual-funds/fixtures/mfC";
import type { PrintDocument } from "./print/document/documentTypes";
import type { AnalyticsExportPayload } from "./features/analytics/types";

describe("main entry", () => {
  beforeEach(() => {
    invalidateApiCache();
    analyticsStore.invalidate();
    delete document.documentElement.dataset.printReady;
    delete document.documentElement.dataset.printError;
    vi.spyOn(HTMLImageElement.prototype, "complete", "get").mockReturnValue(true);
    Object.defineProperty(document, "fonts", {
      configurable: true,
      value: { ready: Promise.resolve() },
    });
  });

  afterEach(() => {
    cleanup();
    invalidateApiCache();
    analyticsStore.invalidate();
    setTokenOverride(null);
    for (const key of ["print", "printReady", "printError", "theme"]) {
      delete document.documentElement.dataset[key];
    }
    document.documentElement.classList.remove("dark");
    window.history.replaceState(null, "", "/");
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });

  it("draws each print address: /print/report, /print/document, /print/analytics", async () => {
    const members = [{ id: "11111111-1111-4111-8111-111111111111", name: "Demo Member" }];
    const meta = { holderName: "Demo Holder", scopeName: "Demo Family", memberCount: 1 };
    const opts = btoa(
      JSON.stringify({
        scope: "family",
        sectionIds: [],
        cover: false,
        dataDates: false,
        showFolios: "masked",
        jobId: "demo-job",
        members,
        meta,
      }),
    )
      .replaceAll("+", "-")
      .replaceAll("/", "_")
      .replace(/=+$/, "");

    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response(JSON.stringify(analyticsMfC()), { status: 200 })),
    );
    window.history.replaceState(null, "", `/print/report#pass=demo-print-pass&opts=${opts}`);
    const reportView = render(<RootEntry />);
    await waitFor(() => expect(document.documentElement.dataset.printReady).toBe("true"), { timeout: 10_000 });
    reportView.unmount();
    delete document.documentElement.dataset.printReady;
    delete document.documentElement.dataset.printError;

    const docPayload: PrintDocument = {
      kind: "tax",
      title: "Tax Report",
      file_name: "tax-report.pdf",
      subtitle: "Demo Family",
      parts: [],
      chips: [],
      rule_version: null,
    };
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response(JSON.stringify(docPayload), { status: 200 })),
    );
    window.history.replaceState(null, "", "/print/document#pass=demo-pass&job=job-1");
    const docView = render(<RootEntry />);
    await waitFor(() => expect(document.documentElement.dataset.printReady).toBe("true"), { timeout: 10_000 });
    docView.unmount();
    delete document.documentElement.dataset.printReady;
    delete document.documentElement.dataset.printError;

    const analyticsPayload: AnalyticsExportPayload = {
      scopeName: "Family Aggregate",
      allocation: { by_category: [], by_amc: [], total_value: "100000" },
      ter: null,
      terComparison: null,
      ranking: null,
      fundManager: null,
      portfolioBenchmark: null,
      fundBenchmark: null,
    };
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response(JSON.stringify(analyticsPayload), { status: 200 })),
    );
    window.history.replaceState(null, "", "/print/analytics?token=tok-123");
    const analyticsView = render(<RootEntry />);
    await waitFor(() => expect(document.documentElement.dataset.printReady).toBe("true"), { timeout: 10_000 });
    analyticsView.unmount();
  }, 30_000);

  it("has both logos in the page, in light and in dark", () => {
    const { container, rerender } = render(
      <>
        <UnifolioLogo />
        <UnifolioRingMark />
      </>,
    );

    expect(container.querySelector('img[src="/brand/unifolio-logo-light.png"]')).toBeInTheDocument();
    expect(container.querySelector('img[src="/brand/unifolio-logo-dark.png"]')).toBeInTheDocument();
    expect(container.querySelector('img[src="/brand/unifolio-ring.png"]')).toBeInTheDocument();
    expect(container.querySelector('img[src="/brand/unifolio-ring-dark.png"]')).toBeInTheDocument();

    document.documentElement.classList.add("dark");
    rerender(
      <>
        <UnifolioLogo />
        <UnifolioRingMark />
      </>,
    );

    expect(container.querySelector('img[src="/brand/unifolio-logo-light.png"]')).toBeInTheDocument();
    expect(container.querySelector('img[src="/brand/unifolio-logo-dark.png"]')).toBeInTheDocument();
    expect(container.querySelector('img[src="/brand/unifolio-ring.png"]')).toBeInTheDocument();
    expect(container.querySelector('img[src="/brand/unifolio-ring-dark.png"]')).toBeInTheDocument();
  });
});
