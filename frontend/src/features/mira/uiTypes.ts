// Types only the screens need. types.ts is the contract with the server: a back-end test compares its names.
import type { PointsIn } from "./miraApi";
import type { PitchStaticData } from "./pitch/PitchCheck";
import type { PromiseBookStaticData } from "./promises/PromiseBook";
import type { Do, Lang, Row, Sheet, Chip, PageContext, Turn, MiraStatus, Briefing, Job, WideSheet, Next, LivesOut, Point, Slider } from "./types";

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
  target?: string | null;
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
  ownExamples?: string[];
  ownRows?: Row[];
  lives: Pick<LivesOut, "total" | "reached" | "columns" | "markers" | "tiles" | "sentence"> & Partial<LivesOut>;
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
  pitch?: PitchStaticData;
  promises?: PromiseBookStaticData;
  brochure?: { title: string; headline: string; sub: string; note: string };
  marks?: Mark[];
  toast?: ToastItem;
  greetingName?: string;
  suggestions?: string[];
  placeholder?: string;
  language?: Lang;
  languageMenuOpen?: boolean;
  heard?: { text: string; chips: Chip[] };
  talkButton?: boolean;
  liveLang?: {
    lang: Lang;
    lookingAt: string;
    question: string;
    lead: string;
    rows: { label: string; value: string }[];
    check: string;
    buttons: string[];
  };
  highlightBox?: [number, number, number, number];
  fills?: { box: [number, number]; text: string }[];
  popup?: boolean;
  talk?: boolean;
  followUps?: Next[];
  lasso?: { d: string; dashed?: boolean };
  pointer?: { left: number; top: number; d?: string };
  tip?: { left: number; top: number; text: string };
  attachment?: { badge: string; name: string };
  staticToast?: { text: string; action: string };
  drawer?: {
    stage: "start" | "sorted" | "done";
    pileMore?: string;
    pileBgs?: string[];
    summaryTitle?: string;
    summaryText?: string;
    choices?: string[];
    confirmLabel?: string;
  };
  say?: {
    savedTitle?: string;
    savedText?: string;
    examples: string[];
  };
  phoneShot?: {
    title: string;
    rows: { label: string; value: string }[];
    badge: string;
  };
  orderLive?: boolean;
  settingsShot?: {
    adults: string;
    portfolioAgreed: string;
    memories: string[];
  };
  adminShot?: {
    dateNote: string;
    switches: { label: string; on: boolean }[];
    tiles: { label: string; value: string }[];
    topics: { label: string; pct: number; count: string; note: string }[];
    needs: { title: string; detail: string; badge: string; warn?: boolean }[];
    health: { label: string; sub?: string; value: string; ok?: boolean }[];
  };
}

export interface CircleChartRegistration {
  chart: string;
  period: string;
  schemeId?: string;
  dates: string[];
  series: { key: string; points: { x: number; y: number; at: string; value?: number }[] }[];
  onSelectRange: (seriesKey: string, fromIndex: number, toIndex: number) => void;
}

export interface UseMiraValue {
  status: MiraStatus | null;
  briefing?: Briefing | null;
  openMira(o?: {
    ask?: string;
    page?: Partial<PageContext>;
    sheet?: Sheet;
    id?: string;
    points?: PointsIn;
    dates?: string[];
    replace?: boolean;
  }): void;
  close(): void;
  isOpen: boolean;
  activeSheet?: Sheet | null;
  closeSheet?: () => void;
  /** A button that came with the briefing. */
  fromBriefing?: (d: Do) => void;
  /** The phone app says when its first page is on screen. */
  showHome?: (on: boolean) => void;
  /** The phone app says how to open an address. Its function returns false for a page the phone does not have. */
  onPhoneOpen?: (open: ((href: string) => boolean) | null) => void;
  circleRange?: { chart: string; series: string; fromIndex: number; toIndex: number } | null;
  setCircleRange?: (range: { chart: string; series: string; fromIndex: number; toIndex: number } | null) => void;
  registerCircleChart?: (reg: CircleChartRegistration | null) => void;
  setLanguage?: (language: Lang) => Promise<void>;
  off?: boolean;
  promisesVersion?: number;
  /** The first question to the server failed, and not because Mira is off. */
  statusFailed?: boolean;
  retryStatus?: () => void;
  /** Data & Privacy hands over what the server answered. */
  takeStatus?: (next: MiraStatus) => void;
  /** Clear active talk when a deleted thread covers it. */
  onThreadDeleted?: (threadId: string | "all") => void;
}
