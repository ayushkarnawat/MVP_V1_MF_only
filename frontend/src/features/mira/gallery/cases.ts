import { m1 } from "../fixtures/m1";
import { m2 } from "../fixtures/m2";
import { m3 } from "../fixtures/m3";
import { m4 } from "../fixtures/m4";
import { m5 } from "../fixtures/m5";
import { m6 } from "../fixtures/m6";
import { m7 } from "../fixtures/m7";
import { m8 } from "../fixtures/m8";
import { m9 } from "../fixtures/m9";
import { x1 } from "../fixtures/x1";
import { x2 } from "../fixtures/x2";
import { k1 } from "../fixtures/k1";
import { k2 } from "../fixtures/k2";
import { k3 } from "../fixtures/k3";
import { k4 } from "../fixtures/k4";
import { k5 } from "../fixtures/k5";
import { k6 } from "../fixtures/k6";
import { k7 } from "../fixtures/k7";
import { k8 } from "../fixtures/k8";
import { liveOpenAwayLong } from "../fixtures/liveOpenAwayLong";
import { liveOpenWhy } from "../fixtures/liveOpenWhy";
import { liveOpenWhatToDo } from "../fixtures/liveOpenWhatToDo";
import { liveLivesCollege } from "../fixtures/live-lives-college";
import { liveLivesOneLife } from "../fixtures/live-lives-one-life";
import { liveLivesRetirement } from "../fixtures/live-lives-retirement";
import { liveLivesAll } from "../fixtures/live-lives-all";
import { liveLivesOwnAsk } from "../fixtures/live-lives-own-ask";
import { liveLivesOwnCard } from "../fixtures/live-lives-own-card";
import { n4 } from "../fixtures/n4";
import { j5 } from "../fixtures/j5";
import { liveCircleStart } from "../fixtures/live-circle-start";
import { liveCircleCircled } from "../fixtures/live-circle-circled";
import { liveCircleHandles } from "../fixtures/live-circle-handles";
import { liveSayTakeMeThere } from "../fixtures/live-say-take-me-there";
import { j1 } from "../fixtures/j1";
import { j2 } from "../fixtures/j2";
import { j3 } from "../fixtures/j3";
import { j4 } from "../fixtures/j4";
import { liveDrawerStart } from "../fixtures/live-drawer-start";
import { liveDrawerSorted } from "../fixtures/live-drawer-sorted";
import { liveDrawerDone } from "../fixtures/live-drawer-done";
import { liveSayCard } from "../fixtures/live-say-card";
import { liveSaySaved } from "../fixtures/live-say-saved";
import { j6 } from "../fixtures/j6";
import { j10 } from "../fixtures/j10";
import { j11 } from "../fixtures/j11";
import { n6 } from "../fixtures/n6";
import { liveCheckSell } from "../fixtures/live-check-sell";
import { liveCheckBuy } from "../fixtures/live-check-buy";
import { liveCheckSip } from "../fixtures/live-check-sip";
import { liveCheckPayment } from "../fixtures/live-check-payment";
import { n1 } from "../fixtures/n1";
import { n2 } from "../fixtures/n2";
import { n3 } from "../fixtures/n3";
import { livePitchResult } from "../fixtures/livePitchResult";
import { j12 } from "../fixtures/j12";
import { liveLangEnglish } from "../fixtures/live-lang-english";
import { liveLangHindi } from "../fixtures/live-lang-hindi";
import { n5 } from "../fixtures/n5";
import { m10 } from "../fixtures/m10";
import { m11 } from "../fixtures/m11";
import type { GalleryCase } from "../uiTypes";

export const GALLERY_CASES: GalleryCase[] = [
  m1,
  m2,
  m3,
  m4,
  m5,
  m6,
  m7,
  m8,
  m9,
  x1,
  x2,
  k1,
  k2,
  k3,
  k4,
  k5,
  k6,
  k7,
  k8,
  liveOpenAwayLong,
  liveOpenWhy,
  liveOpenWhatToDo,
  liveLivesCollege,
  liveLivesOneLife,
  liveLivesRetirement,
  liveLivesAll,
  liveLivesOwnAsk,
  liveLivesOwnCard,
  n4,
  j5,
  liveCircleStart,
  liveCircleCircled,
  liveCircleHandles,
  liveSayTakeMeThere,
  j1,
  j2,
  j3,
  j4,
  liveDrawerStart,
  liveDrawerSorted,
  liveDrawerDone,
  liveSayCard,
  liveSaySaved,
  j6,
  j10,
  j11,
  n6,
  liveCheckSell,
  liveCheckBuy,
  liveCheckSip,
  liveCheckPayment,
  n1,
  n2,
  n3,
  livePitchResult,
  j12,
  liveLangEnglish,
  liveLangHindi,
  n5,
  m10,
  m11,
];

export function getGalleryCase(name: string | null): GalleryCase | undefined {
  if (!name) return undefined;
  return GALLERY_CASES.find(c => c.name === name);
}
