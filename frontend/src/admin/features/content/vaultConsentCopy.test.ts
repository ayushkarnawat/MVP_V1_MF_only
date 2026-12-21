import { expect, it } from "vitest";
import { contentCopy } from "./contentCopy";
import { vaultCardBCopy } from "../../../features/mutual-funds/vault/vaultCopy";
import { contentConsents } from "./fixtures";

it("uses the approved storage consent in the admin fallback and upload screen", () => {
  const addition = "Removing a family member removes their documents. Copies in system backups expire with the backups.";
  expect(contentCopy.vaultText).toContain(addition);
  expect(contentCopy.vaultText).toBe(`**${vaultCardBCopy.consentHeading}**\n\n${vaultCardBCopy.consentPoints.map(point => `- ${point}`).join("\n")}`);
  expect(contentCopy.vaultText).not.toContain("30-day rule");
});

it("previews the approved forwarding wording, including both hold explanations", () => {
  const row = contentConsents.rows.find(item => item.key === "vault_forwarding");
  const text = (row?.body as { text?: string } | undefined)?.text;
  expect(text).toContain("If we cannot tell whose a document is, we hold it for up to 24 hours for you to choose, then remove it.");
  expect(text).toContain("The clean-up can take about an hour longer.");
});
