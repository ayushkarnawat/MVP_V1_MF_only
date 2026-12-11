import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter, useLocation } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import * as client from "@/lib/apiClient";
import notice from "./consent_state.json";
import { ConsentGate } from "./ConsentGate";

afterEach(() => { cleanup(); vi.restoreAllMocks(); });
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
