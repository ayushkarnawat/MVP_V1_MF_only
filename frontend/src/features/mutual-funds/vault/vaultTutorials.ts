import { vaultTutorialCopy } from "./vaultCopy";
import type { VaultTutorialData } from "./vaultTypes";

const registrarChapterSeconds = [3.3, 10.8, 30.6, 43.1];
const camsTutorial: VaultTutorialData = {
  kind: "cams-soa", title: "How to request your Statement of Account from CAMS",
  video: "/vault-tutorial/cams-soa.mp4", poster: "/vault-tutorial/cams-soa.jpg", duration: 53, current_time: 0,
  chapters: vaultTutorialCopy.registrarChapters.map((label, index) => ({
    id: ["request", "form", "inbox", "back"][index], label, seconds: registrarChapterSeconds[index],
    text: ["Press Request Statement on CAMS. The official CAMS website opens in a new tab.", vaultTutorialCopy.fillForm.cams, "CAMS emails the PDF, usually within an hour.", vaultTutorialCopy.forwardingHelp][index],
  })),
  request_url: "https://www.camsonline.com/Investors/Statements/Single-Folio-Account-Statement", request_label: "Request Statement on CAMS ↗", forwarding_enabled: true, ended: false,
};

export const vaultTutorials = { cams: camsTutorial, gmail: {
    ...camsTutorial, kind: "gmail-forwarding", title: "Watch: set up forwarding in Gmail · 41 sec", video: "/vault-tutorial/gmail-forwarding.mp4", poster: "/vault-tutorial/gmail-forwarding.jpg", duration: 41, current_time: 0,
    chapters: vaultTutorialCopy.gmailChapters.map((label, index) => ({ id: ["address", "code", "filter", "done"][index], label, seconds: [2.9, 9.8, 23.0, 36.1][index], text: label })),
    request_url: null, request_label: null,
  },
} satisfies Record<string, VaultTutorialData>;
