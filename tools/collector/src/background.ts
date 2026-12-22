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
    // A closed panel cannot tidy up after itself, and this worker sleeps. The panel that collects holds this lock
    // (usePanelState.ts); Chrome lets it go when that panel closes, also when another window's panel stays open.
    try {
      const { held } = await navigator.locks.query();
      if (!held?.some(lock => lock.name === "unifolio-collect")) await chrome.storage.session.remove("active");
    } catch { /* The download must get its name whatever happens here. */ }
    await determineFilename(item, suggest, chrome.storage);
  }).catch(() => undefined); // one failure must not hold up every later download
  return true;
});
