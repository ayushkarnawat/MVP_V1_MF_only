import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { expect, it, vi } from "vitest";
import { AssetConsentScreen } from "./AssetConsentScreen";
import consentStateText from "./consent_state.json?raw";

const notice: { document_type: "asset_tracking"; document_version: string; content: string; accepted: boolean } = JSON.parse(consentStateText);

it("consent screen blocks Add until agreed (W4)", () => {
  const onAgree = vi.fn();
  const onCancel = vi.fn();
  render(<MemoryRouter><AssetConsentScreen notice={notice} onAgree={onAgree} onCancel={onCancel} /></MemoryRouter>);
  expect(screen.getByText("Before you add gold or property")).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "Track your gold and property" })).toBeInTheDocument();
  expect(screen.getByText("Read this once. You can withdraw at any time from Profile.")).toBeInTheDocument();
  for (const line of notice.content.split("\n")) expect(screen.getByText(line, { exact: false })).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Privacy Policy" })).toBeInTheDocument();
  const agree = screen.getByRole("checkbox", { name: /I agree\./ });
  const add = screen.getByRole("button", { name: "Agree and continue" });
  expect(agree).not.toBeChecked();
  expect(add).toBeDisabled();
  fireEvent.click(add);
  expect(onAgree).not.toHaveBeenCalled();
  fireEvent.click(agree);
  expect(agree).toBeChecked();
  expect(add).toBeEnabled();
  fireEvent.click(add);
  expect(onAgree).toHaveBeenCalledOnce();
  fireEvent.click(agree);
  expect(add).toBeDisabled();
  fireEvent.click(screen.getByRole("button", { name: "Not now" }));
  expect(onCancel).toHaveBeenCalledOnce();
  expect(onAgree).toHaveBeenCalledOnce();
});
