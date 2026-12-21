import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { SiteBanner } from "./SiteBanner";
import { fetchSiteBanner } from "./siteBannerApi";
import { siteBannerCopy as copy } from "./siteBannerCopy";
const bannerWarn = { text: "Synthetic service notice", tone: "warn" as const };
const bannerNone = null;
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
it("a null banner renders no customer status region", () => {
  render(<SiteBanner initialData={bannerNone} />); expect(screen.queryByTestId("mf-site-banner")).not.toBeInTheDocument(); expect(screen.queryByRole("status")).not.toBeInTheDocument();
});
it("a warning banner has the planned test id and status role", () => {
  render(<SiteBanner initialData={bannerWarn} />); const banner = screen.getByTestId("mf-site-banner"); expect(banner).toHaveAttribute("role", "status"); expect(banner).toHaveTextContent(bannerWarn.text);
});
it("public banner API accepts the active response or null without an admin request", async () => {
  const fetch = vi.fn(async (_path: string, _init: RequestInit) => new Response(JSON.stringify(bannerWarn))); vi.stubGlobal("fetch", fetch);
  await expect(fetchSiteBanner()).resolves.toEqual(bannerWarn); expect(fetch.mock.calls[0][0]).toMatch(/\/site-banner$/); expect(fetch.mock.calls[0][0]).not.toContain("/admin/");
  fetch.mockResolvedValue(new Response("null")); await expect(fetchSiteBanner()).resolves.toBeNull();
  fetch.mockResolvedValue(new Response(null, { status: 503 })); await expect(fetchSiteBanner()).rejects.toThrow(copy.NEW_unavailable);
});
