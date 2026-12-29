import { m1 } from "../fixtures/m1";
import { m2 } from "../fixtures/m2";
import { m3 } from "../fixtures/m3";
import { m4 } from "../fixtures/m4";
import { m5 } from "../fixtures/m5";
import { m6 } from "../fixtures/m6";
import { m7 } from "../fixtures/m7";
import { m8 } from "../fixtures/m8";
import { m9 } from "../fixtures/m9";
import { n4 } from "../fixtures/n4";
import { j5 } from "../fixtures/j5";
import { liveCircleStart } from "../fixtures/live-circle-start";
import { liveCircleCircled } from "../fixtures/live-circle-circled";
import { liveCircleHandles } from "../fixtures/live-circle-handles";
import { liveSayTakeMeThere } from "../fixtures/live-say-take-me-there";
import type { GalleryCase } from "../uiTypes";

export const GALLERY_CASES: GalleryCase[] = [m1, m2, m3, m4, m5, m6, m7, m8, m9, n4, j5, liveCircleStart, liveCircleCircled, liveCircleHandles, liveSayTakeMeThere];

export function getGalleryCase(name: string | null): GalleryCase | undefined {
  if (!name) return undefined;
  return GALLERY_CASES.find(c => c.name === name);
}
