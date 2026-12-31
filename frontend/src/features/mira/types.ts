export type Lang = "en" | "hi";
export type Tone = "plain" | "up" | "down" | "warn";
export type Sheet = "pitch" | "drawer" | "order" | "month" | "compare" | "second_you" | "lives" | "promises" | "activity";

export type Do =
  | { kind: "ask"; text: string }
  | { kind: "open"; href: string; card?: string }
  | { kind: "receipt"; id: string }
  | { kind: "job"; id: string; act: "confirm" | "undo" | "cancel" }
  | { kind: "react"; target: "briefing" | "suggestion" | "turn" | "memory"; id: string; value: string }
  | { kind: "sheet"; sheet: Sheet; id?: string }
  | { kind: "draft"; title: string; text: string }               // a text to copy; Mira sends nothing
  | { kind: "focus" };
export interface Next { label: string; primary?: boolean; do: Do }

export interface OpenCell { cell: number; field: string }
export interface Row {
  label: string; value?: string; sub?: string; tone?: Tone; total?: boolean; warn?: boolean;
  mark?: "ok" | "x" | "q" | "nn" | "ask" | "skip"; mark_text?: string;
  bar?: number;
  cells?: string[]; field?: string; open_cells?: OpenCell[] | null; actions?: Next[];
}
export type RowStyle = "facts" | "lines" | "bars" | "overlap" | "table" | "checks" | "steps" | "timeline" | "cards" | "fields" | "opposite";
export interface Point { x: string; y: string; y2?: string; label?: string; tone?: Tone; amount?: string }
export interface Slider { key: string; label: string; min: string; max: string; step: string; value: string; shown: string; unit?: "inr" | "years" }

export type Block = { plain: string } & (
  | { type: "sentence"; text: string; small?: boolean }
  | { type: "figure"; value: string; tone: Tone; caption?: string; receipt_id?: string }
  | { type: "rows"; style: RowStyle; head?: string[]; rows: Row[] }
  | { type: "chart"; chart: "waterfall" | "split" | "lots" | "compare" | "line" | "month" | "sure"; points: Point[]; tabs?: { key: string; label: string; on: boolean }[]; sliders?: Slider[] }
  | { type: "quote"; kind: "note" | "paper"; text: string; small: string; rows?: Row[]; href?: string }
  | { type: "missing"; title: string; text: string; action?: Next }
  | { type: "action"; job: Job }
  | { type: "next"; style: "foot" | "pills"; check?: string; items: Next[] }
);

export interface Chip { kind: "person" | "fund" | "period" | "page"; key: string; label: string; options?: { key: string; label: string }[] }
export interface PageContext { route: string; member_id: string | null; scheme_id?: string; card?: string; period?: string }
export interface Turn {
  id: string; thread_id: string; language: Lang; question: string;
  route: "advice_rule" | "pattern" | "checker" | "model" | "asked" | "quick" | "button";
  chips: Chip[]; blocks: Block[]; highlight: string | null; test_version: boolean; heard?: boolean;
}
export interface TurnIn { text: string; thread_id?: string; chips?: Chip[]; page: PageContext; language: Lang; source: "typed" | "voice" | "button"; sliders?: Record<string, string> }

export interface MiraStatus {
  enabled: boolean; mode: "full" | "quick"; language: Lang; consent: Record<ConsentKey, string | null>;
  suggestions: boolean; voice: boolean; pictures: boolean; questions_left: number; popup: boolean; name: string;
  saved_chats_days: 30 | 90 | 365 | null; remember_facts: boolean; offer: ConsentKey[];   // offer: switched on, still needs a yes
}
/** The published text of one permission, word for word. Its version goes back with the yes. */
export interface ConsentText { key: ConsentKey; version: string; title: string; body: string }
export type ConsentKey = "mira" | "mira_journal" | "mira_vault" | "mira_voice" | "mira_pictures" | "mira_training";
export interface Receipt { id: string; title: string; formula: string; inputs: Row[]; figures: Row[]; data_dates: Row[]; left_out: string[]; rule_version: string; newer_data: boolean }
export interface Briefing { id: string; since: string; sentence: string; rows: Row[]; items: Next[]; footer: string }

export interface Field { key: string; label: string; value: string | null; kind: "text" | "money" | "date" | "person" | "choice"; options?: { key: string; label: string }[]; unsure: boolean }
export interface Paper { id: string; name: string; kind: string; place: "portfolio" | "vault" | "gold" | "property" | "left_out" | "question"; person: string | null; note: string }
export interface Job {
  id: string; kind: "statement" | "papers" | "gold" | "property" | "member" | "contact" | "note" | "reminder" | "watchlist" | "watch" | "report" | "holdings";
  status: "reading" | "needs" | "ready" | "done" | "undone" | "expired" | "failed";
  title: string; person: string | null; steps: Row[]; fields: Field[]; papers: Paper[]; blocks: Block[];
  needs: { kind: "password" | "person" | "field"; text: string; key?: string; paper_id?: string; options?: { key: string; label: string }[] } | null;
  toast: string | null; can_undo: boolean;
}
export interface WideSheet { sheet: Sheet; id: string; title: string; subtitle: string; left: Block[]; right: Block[]; fields?: Field[]; sliders?: Slider[]; marks?: TextMark[] }
/** A claim in the text of the first sentence on the left: [start, end) in characters. `number` is the place of its check, from 1. */
export interface TextMark { start: number; end: number; number: number }

export type GoalKind = "college" | "home" | "car" | "wedding" | "trip" | "business" | "own" | "retirement" | "career_break" | "job_loss" | "parents";
export interface Goal { id: string; kind: GoalKind; name: string; amount_today: string | null; target_date: string | null; movable: boolean; on: boolean }
export interface LivesIn { mode: "save" | "spend" | "all"; goal_ids: string[]; pot: string; monthly: string; amount?: string; target_date?: string; spend_monthly?: string; years?: number; moves?: Record<string, number>; member_id: string | null }
export interface LivesOut {
  total: 1000; reached: number; columns: { from: string; to: string; ok: boolean; life_ids: number[] }[]; markers: { label: string; at: string }[];
  tiles: Row[]; per_goal: { goal_id: string; name: string; when: string; note: string; alone: number; together: number; on: boolean; movable: boolean; can_sooner: boolean; can_later: boolean }[];
  sentence: string; help: string | null; try_that: { monthly?: string; move?: string } | null; sliders: Slider[]; note: string | null; missing: Block | null; months_of_history: number;
}
export interface OneLife { life: number; reached: boolean; sentence: string; big: string; tail: string | null; target: string | null; points: Point[] }
/** One goal in the 1,000 lives view. All words and amounts come from the server, in the user's language. */
export interface LivesGoal {
  goal_id: string; label: string; mode: "save" | "spend"; movable: boolean; on: boolean;
  looking_at: string; title: string; question: string; subtitle: string; note: string | null;
  pot: string; sliders: Slider[]; ask: GoalAsk | null;          // ask: something is still missing, so ask before drawing
}
export interface GoalAsk { text: string; options: string[] }
export interface LivesSetup {
  goals: LivesGoal[]; all: Omit<LivesGoal, "goal_id" | "ask" | "mode"> | null;   // all: only with two goals or more
  examples: string[]; missing: Block | null;                    // missing: too little history, so no lives at all
}
/** A goal read from the user's own words. Nothing is saved until PUT /goals. */
export interface GoalDraft {
  kind: GoalKind; name: string; amount_today: string | null; target_date: string | null;
  rows: Row[]; ask: GoalAsk | null;                             // rows: cost today, when, cost by then
}
