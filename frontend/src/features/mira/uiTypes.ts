// Types only the screens need. types.ts is the contract with the server: a back-end test compares its names.
import type { Do, Sheet, Chip, PageContext, Turn, MiraStatus, Briefing, Job, WideSheet, Next, LivesOut, Point, Slider } from "./types";

export type Mark = { kind: "lit" | "pointer" | "circle" | "fill"; box: [number, number, number, number]; label?: string };
export interface ToastItem { text: string; onUndo?: () => void }
export interface LivesGoalRow {
  goal_id: string;
  name: string;
  label: string;
  when: string;
  sub: string;
  movable: boolean;
  on?: boolean;
  canSooner?: boolean;
  canLater?: boolean;
}

export interface LivesOneLifeView {
  lead: string;
  big: string;
  tail?: string;
  points: Point[];
  targetY?: string;
}

export interface LivesOwnDraft {
  name: string;
  costToday: string;
  when: string;
  costByThen: string;
  amount: string;
  target_date: string;
}

export interface LivesCaseData {
  title: string;
  activeKey: string;
  lookingAt: string;
  memberName: string;
  question: string;
  subtitle: string;
  mode: "save" | "spend" | "all";
  ownMode?: "ask" | "card";
  sliders: Slider[];
  todayPricesNote?: string;
  savingSlider?: Slider;
  allGoals?: LivesGoalRow[];
  allHelp?: string;
  oneLife?: LivesOneLifeView;
  ownDraft?: LivesOwnDraft;
  lives: LivesOut;
  selectedLife?: number | null;
}

export interface GalleryCase {
  name: string;
  page?: string;
  chips: Chip[];
  turns: Turn[];
  briefing?: Briefing;
  sheet?: WideSheet;
  job?: Job;
  lives?: LivesCaseData;
  marks?: Mark[];
  toast?: ToastItem;
  greetingName?: string;
  suggestions?: string[];
  placeholder?: string;
  highlightBox?: [number, number, number, number];
  fills?: { box: [number, number]; text: string }[];
  popup?: boolean;
  talk?: boolean;
  followUps?: Next[];
}

export interface UseMiraValue {
  status: MiraStatus | null;
  briefing?: Briefing | null;
  openMira(o?: { ask?: string; page?: Partial<PageContext>; sheet?: Sheet; id?: string }): void;
  close(): void;
  isOpen: boolean;
  activeSheet?: Sheet | null;
  closeSheet?: () => void;
  /** A button that came with the briefing. */
  fromBriefing?: (d: Do) => void;
  /** The phone app says when its first page is on screen. */
  showHome?: (on: boolean) => void;
}
