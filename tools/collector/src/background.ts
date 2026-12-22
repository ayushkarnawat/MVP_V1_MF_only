import { connect } from "./connect";
import { determineFilename } from "./downloads";
void chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: true });
chrome.runtime.onMessageExternal.addListener((message, sender, respond) => {
  void connect(message, sender, __COLLECTOR_BASE__, chrome.storage.local).then(respond);
  return true;
});
// Serialize read/modify/write events, including bursts of downloads.
let pending = Promise.resolve();
chrome.downloads.onDeterminingFilename.addListener((item, suggest) => {
  pending = pending.then(async () => {
    // A closed panel cannot tidy up after itself, and this worker sleeps, so ask Chrome whether it is open.
    const open = await chrome.runtime.getContexts({ contextTypes: ["SIDE_PANEL"] }).catch(() => []);
    if (open.length === 0) await chrome.storage.session.remove("active").catch(() => undefined);
    await determineFilename(item, suggest, chrome.storage);
  }).catch(() => undefined); // one failure must not hold up every later download
  return true;
});
