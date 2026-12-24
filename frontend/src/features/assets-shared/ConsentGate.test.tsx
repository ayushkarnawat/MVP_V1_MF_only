import { useEffect, useState } from "react";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter, useLocation } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import * as client from "@/lib/apiClient";
import { clearToken, setToken } from "../auth/session";
import { assetGet } from "./api";
import notice from "./consent_state.json";
import { ConsentGate } from "./ConsentGate";

afterEach(() => {
  cleanup();
  clearToken();
  vi.restoreAllMocks();
});
function Location() { return <output>{useLocation().pathname}</output>; }
function mount() { return render(<MemoryRouter><ConsentGate><div>Private assets</div></ConsentGate><Location /></MemoryRouter>); }
it("keeps children unmounted through loading and rejection, then refetches consent after agreement", async () => {
  let accepted = false;
  const fetcher = vi.spyOn(client, "cachedFetch").mockImplementation(async (_url, init) => {
    if (init?.method === "POST") { accepted = true; return Response.json({}); }
    return Response.json({ ...notice, accepted });
  });
  mount();
  expect(screen.queryByText("Private assets")).not.toBeInTheDocument();
  fireEvent.click(await screen.findByRole("checkbox"));
  expect(screen.queryByText("Private assets")).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Agree and continue" }));
  expect(await screen.findByText("Private assets")).toBeInTheDocument();
  expect(fetcher.mock.calls.filter(([, init]) => init?.method === "POST")).toHaveLength(1);
});
it("handles failed agreement and retries without revealing children", async () => {
  let fail = true;
  vi.spyOn(client, "cachedFetch").mockImplementation(async (_url, init) => init?.method === "POST"
    ? Response.json({}, { status: fail ? 500 : 200 }) : Response.json({ ...notice, accepted: !fail }));
  mount();
  fireEvent.click(await screen.findByRole("checkbox"));
  fireEvent.click(screen.getByRole("button", { name: "Agree and continue" }));
  expect(await screen.findByRole("alert")).toBeInTheDocument();
  expect(screen.queryByText("Private assets")).not.toBeInTheDocument();
  fail = false;
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));
  expect(await screen.findByText("Private assets")).toBeInTheDocument();
});
it("handles consent fetch failure and cancel returns to Portfolio", async () => {
  let fail = true;
  vi.spyOn(client, "cachedFetch").mockImplementation(async () => Response.json(fail ? {} : { ...notice, accepted: false }, { status: fail ? 500 : 200 }));
  mount();
  expect(await screen.findByRole("alert")).toBeInTheDocument();
  fail = false;
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));
  fireEvent.click(await screen.findByRole("button", { name: "Not now" }));
  expect(screen.getByText("/portfolio")).toBeInTheDocument();
});

it("second visit to Gold or Real Estate draws the page at once, without /assets/consent", async () => {
  setToken("tok-visit-1");
  const fetcher = vi.spyOn(client, "cachedFetch").mockImplementation(async () =>
    Response.json({ ...notice, accepted: true }),
  );
  const first = mount();
  expect(await screen.findByText("Private assets")).toBeInTheDocument();
  expect(fetcher).toHaveBeenCalledTimes(1);
  first.unmount();

  mount();
  expect(screen.getByText("Private assets")).toBeInTheDocument();
  expect(fetcher).toHaveBeenCalledTimes(1);
});

it("another person signing in is asked again", async () => {
  setToken("tok-alice-lt11");
  const fetcher = vi.spyOn(client, "cachedFetch").mockImplementation(async () =>
    Response.json({ ...notice, accepted: true }),
  );
  const first = mount();
  expect(await screen.findByText("Private assets")).toBeInTheDocument();
  expect(fetcher).toHaveBeenCalledTimes(1);
  first.unmount();

  setToken("tok-bob-lt11");
  mount();
  expect(screen.queryByText("Private assets")).not.toBeInTheDocument();
  expect(await screen.findByText("Private assets")).toBeInTheDocument();
  expect(fetcher).toHaveBeenCalledTimes(2);
});

it("signing out forgets the answer", async () => {
  setToken("tok-signout-1");
  const fetcher = vi.spyOn(client, "cachedFetch").mockImplementation(async () =>
    Response.json({ ...notice, accepted: true }),
  );
  const first = mount();
  expect(await screen.findByText("Private assets")).toBeInTheDocument();
  expect(fetcher).toHaveBeenCalledTimes(1);
  first.unmount();

  clearToken();
  mount();
  expect(screen.queryByText("Private assets")).not.toBeInTheDocument();
  expect(await screen.findByText("Private assets")).toBeInTheDocument();
  expect(fetcher).toHaveBeenCalledTimes(2);
});

it("asks again when a page reply says asset_consent_required", async () => {
  setToken("tok-403-lt11");
  let consentAccepted = true;
  let force403 = false;
  vi.spyOn(client, "cachedFetch").mockImplementation(async (url) => {
    const u = String(url);
    if (u.endsWith("/assets/consent")) {
      return Response.json({ ...notice, accepted: consentAccepted });
    }
    if (force403) {
      return Response.json({ detail: { code: "asset_consent_required" } }, { status: 403 });
    }
    return Response.json({ items: [] });
  });

  function AssetPage() {
    const [err, setErr] = useState<string | null>(null);
    useEffect(() => {
      void assetGet("/gold").catch((e: unknown) => setErr(String(e)));
    }, []);
    return <div>{err ?? "Gold loaded"}</div>;
  }

  const first = render(
    <MemoryRouter>
      <ConsentGate><AssetPage /></ConsentGate>
    </MemoryRouter>,
  );
  expect(await screen.findByText("Gold loaded")).toBeInTheDocument();
  first.unmount();

  consentAccepted = false;
  force403 = true;
  render(
    <MemoryRouter>
      <ConsentGate><AssetPage /></ConsentGate>
    </MemoryRouter>,
  );
  expect(await screen.findByRole("button", { name: "Agree and continue" })).toBeInTheDocument();
});

it("a refusal or an error is never remembered", async () => {
  setToken("tok-refuse-lt11");
  let mode: "error" | "refuse" | "accept" = "error";
  const fetcher = vi.spyOn(client, "cachedFetch").mockImplementation(async () => {
    if (mode === "error") return Response.json({}, { status: 500 });
    return Response.json({ ...notice, accepted: mode === "accept" });
  });

  const first = mount();
  expect(await screen.findByRole("alert")).toBeInTheDocument();
  first.unmount();

  mode = "refuse";
  const second = mount();
  expect(await screen.findByRole("button", { name: "Agree and continue" })).toBeInTheDocument();
  expect(screen.queryByText("Private assets")).not.toBeInTheDocument();
  second.unmount();

  mode = "accept";
  mount();
  expect(await screen.findByText("Private assets")).toBeInTheDocument();
  expect(fetcher).toHaveBeenCalledTimes(3);
});

it("a form being filled in keeps its text when the page redraws after the first check", async () => {
  setToken("tok-redraw-1");
  vi.spyOn(client, "cachedFetch").mockImplementation(async () => Response.json({ ...notice, accepted: true }));
  const page = () => <MemoryRouter><ConsentGate><input aria-label="Grams" /></ConsentGate></MemoryRouter>;
  const { rerender } = render(page());
  fireEvent.change(await screen.findByLabelText("Grams"), { target: { value: "12" } });
  rerender(page());
  expect(screen.getByLabelText("Grams")).toHaveValue("12");
});

it("shows the error with Try again, and does not keep asking, when no consent text is published", async () => {
  setToken("tok-no-notice-1");
  const fetcher = vi.spyOn(client, "cachedFetch").mockImplementation(async () =>
    Response.json({ detail: { code: "asset_consent_required" } }, { status: 403 }));
  mount();
  expect(await screen.findByRole("alert")).toBeInTheDocument();
  await new Promise((done) => setTimeout(done, 50));
  expect(fetcher).toHaveBeenCalledTimes(1);
  expect(screen.queryByText("Private assets")).not.toBeInTheDocument();
});
