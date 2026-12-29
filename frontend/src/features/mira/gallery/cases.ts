import { m1 } from "../fixtures/m1";
import { m2 } from "../fixtures/m2";
import { m3 } from "../fixtures/m3";
import { m4 } from "../fixtures/m4";
import { m5 } from "../fixtures/m5";
import { m6 } from "../fixtures/m6";
import { m7 } from "../fixtures/m7";
import { m8 } from "../fixtures/m8";
import { m9 } from "../fixtures/m9";
import { liveLivesCollege } from "../fixtures/live-lives-college";
import { liveLivesOneLife } from "../fixtures/live-lives-one-life";
import { liveLivesRetirement } from "../fixtures/live-lives-retirement";
import { liveLivesAll } from "../fixtures/live-lives-all";
import { liveLivesOwnAsk } from "../fixtures/live-lives-own-ask";
import { liveLivesOwnCard } from "../fixtures/live-lives-own-card";
import type { GalleryCase } from "../uiTypes";

export const GALLERY_CASES: GalleryCase[] = [m1, m2, m3, m4, m5, m6, m7, m8, m9, liveLivesCollege, liveLivesOneLife, liveLivesRetirement, liveLivesAll, liveLivesOwnAsk, liveLivesOwnCard];

export function getGalleryCase(name: string | null): GalleryCase | undefined {
  if (!name) return undefined;
  return GALLERY_CASES.find(c => c.name === name);
}
