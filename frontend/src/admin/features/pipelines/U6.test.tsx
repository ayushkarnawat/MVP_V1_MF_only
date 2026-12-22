import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { CollectorDevices } from "./CollectorDevices";
import { connectCollector } from "./connectCollector";
import { collectors } from "./panel/fixtures";

type Browser = Parameters<typeof CollectorDevices>[0]["browser"];
const noop = () => undefined;
const show = (browser: Browser, on: { onConnect?: () => void; onRevoke?: (device: (typeof collectors)[number]) => void } = {}) =>
  render(<CollectorDevices browser={browser} devices={collectors} today="2027-02-08" onConnect={on.onConnect ?? noop} onRevoke={on.onRevoke ?? noop} />);
const cells = (row: HTMLElement) => within(row).getAllByRole("cell").map(cell => (cell.textContent ?? "").replace(/\s+/g, " ").trim());

describe("CollectorDevices", () => {
  it("shows the page words and what connecting does", () => {
    const { container } = show({ state: "installed", expires_at: null });
    expect(container).toHaveTextContent("The Chrome extension that sends the files you download. It never reads anything else.");
    expect(container).toHaveTextContent("What connecting does. Gives this browser its own key. The key can read the due list and send files. It cannot see users, portfolios or other Admin pages. It ends after 90 days, or when you revoke it here.");
  });

  it("installed: connects once per press", async () => {
    const onConnect = vi.fn();
    show({ state: "installed", expires_at: null }, { onConnect });
    expect(screen.getByTestId("amc-connect-state")).toHaveTextContent("The Collector is installed. It is not connected yet.");
    await userEvent.click(screen.getByRole("button", { name: "Connect this browser" }));
    expect(onConnect).toHaveBeenCalledTimes(1);
  });

  it("the three states without a drawing use the approved words", () => {
    const first = show({ state: "not_installed", expires_at: null });
    expect(screen.getByTestId("amc-connect-state")).toHaveTextContent("The Collector is not installed in this browser.");
    expect(screen.queryByTestId("amc-connect")).toBeNull();
    first.unmount();
    const second = show({ state: "connected", expires_at: "2027-03-22T05:00:00Z" });
    expect(screen.getByTestId("amc-connect-state")).toHaveTextContent("This browser is connected until 22 Mar 2027.");
    expect(screen.queryByTestId("amc-connect")).toBeNull();
    second.unmount();
    show({ state: "expired", expires_at: "2027-02-01T05:00:00Z" });
    expect(screen.getByTestId("amc-connect-state")).toHaveTextContent("This browser is no longer connected.");
    expect(screen.getByTestId("amc-connect")).toHaveTextContent("Connect again");
  });

  it("lists the browsers", () => {
    show({ state: "installed", expires_at: null });
    expect(screen.getAllByRole("columnheader").map(h => h.textContent).filter(Boolean)).toEqual(["Browser", "Connected", "Last used", "Files this month"]);
    expect(screen.getAllByTestId("amc-device-row").map(cells)).toEqual([
      ["Work laptop · Unifolio data profile", "5 Feb", "Today 10:42", "62 files", "Revoke"],
      ["Intern laptop · Unifolio data profile", "6 Feb", "Yesterday", "21 files", "Revoke"],
      ["Old laptop", "12 Jan", "–", "0 files", "Revoked 1 Feb"],
    ]);
  });

  it("asks once before revoking", async () => {
    const onRevoke = vi.fn();
    show({ state: "installed", expires_at: null }, { onRevoke });
    const press = () => userEvent.click(screen.getAllByTestId("amc-revoke")[0]);
    await press();
    const dialog = screen.getByRole("dialog");
    expect(dialog).toHaveTextContent("Disconnect Work laptop · Unifolio data profile?");
    await userEvent.click(within(dialog).getByRole("button", { name: "Cancel" }));
    expect(onRevoke).not.toHaveBeenCalled();
    await press();
    await userEvent.dblClick(within(screen.getByRole("dialog")).getByRole("button", { name: "Revoke" }));
    expect(onRevoke).toHaveBeenCalledExactlyOnceWith(collectors[0]);
  });
});

describe("connectCollector", () => {
  afterEach(() => vi.unstubAllGlobals());
  const payload = { base: "https://admin.example.test", key: "k".repeat(43), name: "Work laptop" };

  it("hands the key to the extension and keeps nothing", async () => {
    const sendMessage = vi.fn((_id: string, _message: unknown, reply: (answer: unknown) => void) => reply({ ok: true }));
    vi.stubGlobal("chrome", { runtime: { sendMessage } });
    const log = vi.spyOn(console, "log");
    await expect(connectCollector("abc", payload)).resolves.toBe("connected");
    expect(sendMessage.mock.calls[0][0]).toBe("abc");
    expect(sendMessage.mock.calls[0][1]).toMatchObject(payload);
    expect(JSON.stringify({ ...localStorage, ...sessionStorage })).not.toContain(payload.key);
    expect(log).not.toHaveBeenCalled();
  });

  it("says not installed when there is no extension or no answer", async () => {
    vi.stubGlobal("chrome", undefined);
    await expect(connectCollector("abc", payload)).resolves.toBe("not_installed");
    const runtime = { lastError: { message: "Could not establish connection" }, sendMessage: (_id: string, _m: unknown, reply: (answer?: unknown) => void) => reply() };
    vi.stubGlobal("chrome", { runtime });
    await expect(connectCollector("abc", payload)).resolves.toBe("not_installed");
  });
});

it("no sample word is left in a component", () => {
  expect(readFileSync(resolve("src/admin/features/pipelines/CollectorDevices.tsx"), "utf8")).not.toMatch(/Work laptop|Intern|Old laptop|\b62\b/);
});
