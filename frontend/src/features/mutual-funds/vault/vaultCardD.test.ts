import { expect, it } from "vitest";
import { vaultForwardingCopy, vaultForwardingSetupNote, vaultTutorialCopy } from "./vaultCopy";
import { vaultForwardingFixtures, vaultTutorialFixtures, vaultWrittenInstructionsFixtures } from "../fixtures/vaultFixtures";
it.each([
  ["cams", "Choose the mutual fund. Enter your folio number and the email registered with it. Choose Since inception and PDF. Set a password and remember it. Then submit.", "https://www.camsonline.com/Investors/Statements/Single-Folio-Account-Statement"],
  ["kfintech", "Choose Folio and PDF. Select the fund and enter your folio number. Set a password and remember it. Fill in the security check, then submit.", "https://mfs.kfintech.com/investor/General/AccountStatement"],
] as const)("uses approved %s form instructions and request link", (registrar, text, url) => {
  const instructions = registrar === "cams" ? vaultTutorialFixtures.cams : vaultWrittenInstructionsFixtures.kfintech;
  const formText = "chapters" in instructions ? instructions.chapters.find(chapter => chapter.id === "form")?.text : instructions.steps[1];
  expect(formText).toBe(text);
  expect(instructions.request_url).toBe(url);
});
it("KFintech has approved written steps and no video metadata", () => {
  const instructions = vaultWrittenInstructionsFixtures.kfintech;
  expect(instructions.registrar).toBe("KFintech");
  expect(instructions.steps).toEqual([
    "Press Request Statement on KFintech. The official KFintech website opens in a new tab.",
    "Choose Folio and PDF. Select the fund and enter your folio number. Set a password and remember it. Fill in the security check, then submit.",
    "KFintech emails the PDF, usually within an hour.",
    vaultTutorialCopy.forwardingHelp,
  ]);
  expect(instructions).not.toHaveProperty("video");
  expect(instructions).not.toHaveProperty("poster");
  expect(instructions).not.toHaveProperty("duration");
  expect(vaultTutorialFixtures).not.toHaveProperty("kfintech");
  expect(vaultTutorialFixtures).not.toHaveProperty("kfintechEnd");
});
it("pins approved forwarding help and the R4-free setup note", () => {
  expect(vaultTutorialCopy.forwardingHelp).toBe("With forwarding on, it reaches your vault by itself. Otherwise, upload it here and type the same password.");
  expect(vaultForwardingSetupNote).toBe("Older statements already in your inbox aren't forwarded by a new filter. Forward them by hand.");
  expect(vaultForwardingCopy.filter).toBe("from:(camsonline.com OR kfintech.com OR nsdl.co.in OR cdslindia.com) has:attachment");
  expect(vaultForwardingFixtures.code.inbox.gmail_code).toBe("482913");
});
it("uses approved chapter names and exact timings for the CAMS and Gmail videos", () => {
  expect(vaultTutorialCopy.registrarChapters).toEqual(["1. Request", "2. Fill the form", "3. Inbox", "4. Back to Unifolio"]);
  expect(vaultTutorialCopy.gmailChapters).toEqual(["Add address", "Confirm code", "Create filter", "Done"]);
  expect(vaultTutorialFixtures.cams.duration).toBe(53);
  expect(vaultTutorialFixtures.cams.chapters.map(c => c.seconds)).toEqual([3.3, 10.8, 30.6, 43.1]);
  expect(vaultTutorialFixtures.gmail.duration).toBe(41);
  expect(vaultTutorialFixtures.gmail.chapters.map(c => c.seconds)).toEqual([2.9, 9.8, 23.0, 36.1]);
  for (const data of [vaultTutorialFixtures.cams, vaultTutorialFixtures.gmail]) {
    expect(data.chapters.map(c => c.label)).toEqual(data.kind === "gmail-forwarding" ? vaultTutorialCopy.gmailChapters : vaultTutorialCopy.registrarChapters);
    expect(data.chapters.every((chapter, i) => chapter.seconds >= 0 && chapter.seconds < data.duration && (i === 0 || chapter.seconds > data.chapters[i - 1].seconds))).toBe(true);
  }
});
