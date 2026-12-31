import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { ApiError } from "@/lib/apiClient";
import { MIRA_COPY } from "../copy";
import { getGoals, getLivesSetup, getOneLife, readGoal, runLives, saveGoals } from "../livesApi";
import type { GoalDraft, Lang, LivesGoal, LivesIn, LivesOut, LivesSetup, OneLife, Slider } from "../types";
import type { LivesGoalRow } from "../uiTypes";
import { Dots } from "./Dots";
import type { GoalScenario } from "./GoalPicker";
import { LivesPanel } from "./LivesPanel";

const NEW = "new";
const ALL = "all";
const WAIT_MS = 300;

export interface LivesViewProps {
  memberName: string;
  memberId: string | null;
  hidden?: boolean;
  language?: Lang;
  /** The phone app: always one column. */
  phone?: boolean;
  onClose: () => void;
}

type Values = Record<string, string>;
interface Own { step: "ask" | "card"; draft: GoalDraft | null; goalId?: string; draftId?: string }

const rupees = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 });

/** Below 1280 px the panel would cover the dots, so it goes under them. */
function useRoomBeside(phone: boolean) {
  const query = "(min-width: 1280px)";
  const [wide, setWide] = useState(() => window.matchMedia?.(query).matches ?? true);
  useEffect(() => {
    const media = window.matchMedia?.(query);
    if (!media?.addEventListener) return;
    const update = () => setWide(media.matches);
    media.addEventListener("change", update);
    return () => media.removeEventListener("change", update);
  }, []);
  return wide && !phone;
}

/**
 * 1,000 possible futures for a goal. Every word and amount comes from the server: nothing here invents a goal,
 * a name or a sum. The slider keys are the field names of LivesIn.
 */
export function LivesView({ memberName, memberId, hidden = false, language = "en", phone = false, onClose }: LivesViewProps) {
  const copy = MIRA_COPY[language];
  const beside = useRoomBeside(phone);
  const [setup, setSetup] = useState<LivesSetup | null>(null);
  const [tab, setTab] = useState<string | null>(null);
  const [drawnTab, setDrawnTab] = useState<string | null>(null);   // "+ Your own" keeps the last picture behind it
  const [moved, setMoved] = useState<Record<string, Values>>({});
  const [off, setOff] = useState<string[]>([]);
  const [moves, setMoves] = useState<Record<string, number>>({});
  const [result, setResult] = useState<{ tab: string; key: string; lives: LivesOut } | null>(null);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [tries, setTries] = useState(0);
  const [selectedLife, setSelectedLife] = useState<number | null>(null);
  const [oneLife, setOneLife] = useState<OneLife | null>(null);
  const [own, setOwn] = useState<Own>({ step: "ask", draft: null });
  const [ownBusy, setOwnBusy] = useState(false);
  const oneRef = useRef<AbortController | null>(null);
  const ownRef = useRef<AbortController | null>(null);
  const lastTab = useRef<string | null>(null);

  const words = useCallback((err: unknown) =>
    (err instanceof ApiError ? (err.payload as { message?: string } | null)?.message : undefined) ?? copy.streamFailedText, [copy]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key !== "Escape" || e.defaultPrevented) return;
      e.preventDefault();
      onClose();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [onClose]);

  useEffect(() => () => { oneRef.current?.abort(); ownRef.current?.abort(); }, []);

  const open = useCallback((found: LivesSetup, next: string) => {
    setSetup(found);
    setTab(next);
    const goal = found.goals.find(g => g.goal_id === next);
    setOwn({ step: "ask", draft: null, goalId: goal?.ask ? goal.goal_id : undefined });
    if (next !== NEW && !goal?.ask) setDrawnTab(next);
  }, []);

  useEffect(() => {
    if (setup) return;
    const controller = new AbortController();
    setBusy(true);
    setError(null);
    getLivesSetup(memberId, controller.signal)
      .then(found => {
        setOff(found.goals.filter(g => !g.on).map(g => g.goal_id));
        open(found, (found.goals.find(g => !g.ask) ?? found.goals[0])?.goal_id ?? NEW);
        setBusy(false);
      })
      .catch(err => {
        if (controller.signal.aborted) return;
        setError(words(err));
        setBusy(false);
      });
    return () => controller.abort();
  }, [memberId, open, setup, tries, words]);

  const drawn: LivesGoal | undefined = setup?.goals.find(g => g.goal_id === drawnTab);
  const view = drawnTab === ALL ? setup?.all : drawn;
  const missing = result && result.tab === drawnTab ? (result.lives.missing ?? setup?.missing) : setup?.missing;

  /** What the server is asked for. Null when there is nothing to draw. */
  const body = useMemo<LivesIn | null>(() => {
    if (!setup || setup.missing || !drawnTab || !view) return null;
    const value = (key: string) => moved[drawnTab]?.[key] ?? view.sliders.find(s => s.key === key)?.value;
    const base = { pot: value("pot") ?? view.pot, monthly: value("monthly") ?? "0", member_id: memberId };
    if (drawnTab === ALL) {
      const goal_ids = setup.goals.filter(g => g.mode === "save" && !g.ask && !off.includes(g.goal_id)).map(g => g.goal_id);
      return { ...base, mode: "all", goal_ids, moves };
    }
    return {
      ...base,
      mode: (view as LivesGoal).mode,
      goal_ids: [drawnTab],
      amount: value("amount"),
      spend_monthly: value("spend_monthly"),
      years: value("years") === undefined ? undefined : Number(value("years")),
    };
  }, [setup, drawnTab, view, moved, off, moves, memberId]);

  // One place asks for the lives. Whatever changed, the older request is dropped and its reply can never arrive late.
  const key = body ? JSON.stringify(body) : "";
  const latestBody = useRef(body);
  latestBody.current = body;
  useEffect(() => {
    const ask = latestBody.current;
    if (!key || !ask || !drawnTab) return;
    const controller = new AbortController();
    const wait = lastTab.current === drawnTab ? WAIT_MS : 0;
    lastTab.current = drawnTab;
    oneRef.current?.abort();
    setSelectedLife(null);
    setOneLife(null);
    setBusy(true);
    setError(null);
    const timer = setTimeout(() => {
      runLives(ask, controller.signal)
        .then(lives => { setResult({ tab: drawnTab, key, lives }); setBusy(false); })
        .catch(err => {
          if (controller.signal.aborted) return;
          setError(words(err));
          setBusy(false);
        });
    }, wait);
    return () => { clearTimeout(timer); controller.abort(); };
  }, [key, drawnTab, tries, words]);

  // Figures of another goal are never shown under this one's name.
  const lives = result && result.tab === drawnTab ? result.lives : null;
  const current = Boolean(result && result.key === key);

  const shownText = (s: Slider, value: string) => {
    const n = Number(value) || 0;
    if (s.unit === "inr") return rupees.format(n);
    if (s.unit === "years") return copy.livesYears.replace("{n}", String(n));
    return s.shown;
  };
  const sliders = (view?.sliders ?? []).map(s => {
    const mine = drawnTab ? moved[drawnTab]?.[s.key] : undefined;
    const said = lives?.sliders.find(x => x.key === s.key);
    const value = mine ?? s.value;
    return { ...s, value, shown: said?.value === value ? said.shown : mine === undefined ? s.shown : shownText(s, value) };
  });
  const move = (sliderKey: string, value: string) => {
    if (drawnTab) setMoved(prev => ({ ...prev, [drawnTab]: { ...prev[drawnTab], [sliderKey]: value } }));
  };

  const selectTab = (next: string) => {
    if (!setup) return;
    ownRef.current?.abort();
    setOwnBusy(false);
    setNotice(null);
    open(setup, next);
  };

  const selectLife = (life: number) => {
    if (!body || !current) return;
    oneRef.current?.abort();
    const controller = new AbortController();
    oneRef.current = controller;
    setSelectedLife(life);
    getOneLife({ ...body, life }, controller.signal)
      .then(setOneLife)
      .catch(err => { if (!controller.signal.aborted) setNotice(words(err)); });
  };

  const asked = setup?.goals.find(g => g.goal_id === tab)?.ask ?? null;
  const asking = tab === NEW || asked !== null;

  const sayOwn = (text: string) => {
    const from = setup?.goals.find(g => g.goal_id === tab && g.ask);
    const goalId = own.goalId ?? from?.goal_id;
    if (!asking) setTab(NEW);
    ownRef.current?.abort();
    const controller = new AbortController();
    ownRef.current = controller;
    setOwnBusy(true);
    setNotice(null);
    const known = own.draft ?? undefined;
    const run = async () => {
      // Answering about a saved goal: start from what is saved, so its name and date are not lost.
      let draft = known;
      if (!draft && goalId) {
        const saved = (await getGoals(controller.signal)).find(g => g.id === goalId);
        if (saved) draft = { kind: saved.kind, name: saved.name, amount_today: saved.amount_today, target_date: saved.target_date, rows: [], ask: asked };
      }
      return readGoal(text, draft, controller.signal);
    };
    run()
      .then(draft => {
        setOwn(prev => ({
          step: draft.ask ? "ask" : "card",
          draft,
          goalId,
          draftId: prev.draftId ?? `new-${Date.now()}`,
        }));
        setOwnBusy(false);
      })
      .catch(err => {
        if (controller.signal.aborted) return;
        setNotice(words(err));
        setOwnBusy(false);
      });
  };

  const confirmOwn = async () => {
    const draft = own.draft;
    if (!draft || ownBusy) return;
    setOwnBusy(true);
    setNotice(null);
    try {
      // Read the list again: PUT replaces it, and another window may have changed it.
      const before = await getGoals();
      const filled = { kind: draft.kind, name: draft.name, amount_today: draft.amount_today, target_date: draft.target_date };
      const existing = own.goalId ? undefined : before.find(
        g => g.kind === filled.kind && g.name === filled.name && g.amount_today === filled.amount_today && g.target_date === filled.target_date,
      );
      const draftId = own.draftId ?? `new-${Date.now()}`;
      const next = own.goalId && before.some(g => g.id === own.goalId)
        ? before.map(g => (g.id === own.goalId ? { ...g, ...filled } : g))
        : existing
          ? before
          : [...before, { id: draftId, ...filled, movable: true, on: true }];
      const saved = existing ? before : await saveGoals(next);
      const id = own.goalId ?? existing?.id ?? saved.find(g => !before.some(b => b.id === g.id))?.id;
      const found = await getLivesSetup(memberId);
      open(found, found.goals.find(g => g.goal_id === id)?.goal_id ?? found.goals[0]?.goal_id ?? NEW);
      setNotice(copy.livesOwnAddedToast);
    } catch (err) {
      setNotice(words(err));
    }
    setOwnBusy(false);
  };

  const rows: LivesGoalRow[] = drawnTab !== ALL ? [] : (lives?.per_goal ?? []).map(g => ({
    goal_id: g.goal_id,
    name: setup?.goals.find(x => x.goal_id === g.goal_id)?.label ?? g.name,
    label: g.name,
    when: g.when,
    sub: g.note,
    movable: g.movable,
    on: !off.includes(g.goal_id),
    canSooner: g.can_sooner,
    canLater: g.can_later,
  }));

  const toggle = (goalId: string, on: boolean) => {
    if (!on && rows.filter(r => r.on).length <= 1) {
      setNotice(copy.livesKeepOneGoalToast);
      return;
    }
    setNotice(null);
    setOff(prev => (on ? prev.filter(id => id !== goalId) : [...prev, goalId]));
  };
  const step = (goalId: string, by: number) => setMoves(prev => ({ ...prev, [goalId]: (prev[goalId] ?? 0) + by }));
  const tryThat = () => {
    const change = lives?.try_that;
    if (change?.monthly) move("monthly", change.monthly);
    if (change?.move) step(change.move, 1);
  };

  const scenarios: GoalScenario[] = setup
    ? [
        ...setup.goals.map(g => ({ key: g.goal_id, label: g.label })),
        ...(setup.all ? [{ key: ALL, label: setup.all.label }] : []),
        { key: NEW, label: copy.livesNew },
      ]
    : [];
  const ownQuestion = own.draft?.ask ?? (own.draft ? null : asked);

  const panel = (
    <LivesPanel
      lookingAt={view?.looking_at ?? copy.livesYourGoals}
      memberName={memberName}
      question={!asking ? (view?.question ?? "") : own.step === "card" ? (own.draft?.name ?? "") : (ownQuestion?.text ?? copy.livesOwnQuestion)}
      subtitle={!asking ? (view?.subtitle ?? "") : own.step === "card" ? copy.livesOwnCheck : ownQuestion ? "" : copy.livesOwnSub}
      mode={drawnTab === ALL ? "all" : (drawn?.mode ?? "save")}
      ownMode={asking && setup ? own.step : undefined}
      ownExamples={ownQuestion?.options ?? setup?.examples ?? []}
      ownRows={own.draft?.rows ?? []}
      ownBusy={ownBusy}
      sliders={drawnTab === ALL ? [] : sliders}
      todayPricesNote={lives?.note ?? view?.note ?? ""}
      savingSlider={drawnTab === ALL ? sliders.find(s => s.key === "monthly") : undefined}
      allGoals={rows}
      allHelp={lives?.help}
      hideTryThat={!lives?.try_that}
      oneLife={oneLife ? { lead: oneLife.sentence, big: oneLife.big, tail: oneLife.tail ?? undefined, points: oneLife.points, target: oneLife.target } : null}
      notice={notice}
      hidden={hidden}
      language={language}
      noLives={!lives || Boolean(missing)}
      onClose={onClose}
      onSliderChange={move}
      onSavingChange={value => move("monthly", value)}
      onToggleGoal={toggle}
      onStepGoal={step}
      onTryThat={tryThat}
      onPickPreset={place => {
        const ids = lives?.columns.flatMap(c => c.life_ids) ?? [];
        const life = ids[Math.min(ids.length - 1, place)];
        if (life !== undefined) selectLife(life);
      }}
      onSendOwn={sayOwn}
      onConfirmOwn={() => void confirmOwn()}
      onRedoOwn={() => { setNotice(null); setOwn(prev => ({ step: "ask", draft: null, goalId: prev.goalId })); }}
    />
  );

  // The approved styles hang on this id, so both halves carry it when the panel stands apart at the right edge.
  const wrap = (children: React.ReactNode, extra = "") => (
    <div className={`mira-shot mira-app mira-live${extra}`} id="mira-lv-lives">
      <div className="mira-stage">{children}</div>
    </div>
  );
  const dots = (
    <Dots
      title={view?.title ?? copy.livesYourGoals}
      activeKey={tab ?? ""}
      scenarios={scenarios}
      lives={lives}
      missing={missing?.type === "missing" ? { title: missing.title, text: missing.text } : null}
      selectedLife={selectedLife}
      stale={!current}
      busy={busy}
      error={error}
      hidden={hidden}
      language={language}
      onSelectScenario={selectTab}
      onSelectLife={selectLife}
      onRetry={() => setTries(n => n + 1)}
    />
  );
  return beside ? <>{wrap(dots)}{createPortal(wrap(panel), document.body)}</> : wrap(<>{dots}{panel}</>, " mira-under");
}
