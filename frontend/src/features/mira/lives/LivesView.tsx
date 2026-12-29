import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { MIRA_COPY } from "../copy";
import { getGoals, getOneLife, parseOwnGoal, runLives, saveGoals } from "../livesApi";
import type { Goal, Lang, LivesIn, LivesOut, Slider, Turn } from "../types";
import type { LivesGoalRow, LivesOneLifeView, LivesOwnDraft } from "../uiTypes";
import { Dots } from "./Dots";
import type { GoalScenario } from "./GoalPicker";
import { LivesPanel } from "./LivesPanel";

const SLIDER_DEBOUNCE_MS = 250;

export interface LivesViewProps {
  memberName?: string;
  hidden?: boolean;
  language?: Lang;
  onClose: () => void;
}

interface ScenarioMeta {
  key: string;
  label: string;
  lookingAt: string;
  title: string;
  question: string;
  subtitle: string;
  mode: "save" | "spend" | "all";
  pot: string;
  monthly: string;
  sliders: Slider[];
  todayPricesNote: string;
}

const DEFAULT_SCENARIOS: Record<string, ScenarioMeta> = {
  college: {
    key: "college",
    label: "College",
    lookingAt: "Aarav’s college",
    title: "1,000 lives, from today to Aarav’s college",
    question: "Will Aarav’s college money be enough?",
    subtitle: "You have ₹12 lakh for it today. Move these and watch the dots.",
    mode: "save",
    pot: "1200000",
    monthly: "15000",
    sliders: [
      { key: "monthly", label: "SIP each month", min: "0", max: "50000", step: "1000", value: "15000", shown: "₹15,000" },
      { key: "years", label: "Fees are due", min: "3", max: "10", step: "0.5", value: "5.5", shown: "in 5.5 years" },
      { key: "amount", label: "The fees", min: "15", max: "60", step: "1", value: "35", shown: "₹35 lakh" },
    ],
    todayPricesNote: "About ₹25.4 lakh at today’s prices, if they rise 6% a year.",
  },
  house: {
    key: "house",
    label: "House",
    lookingAt: "the house",
    title: "1,000 lives, from today to the house",
    question: "Can we buy the house in four years?",
    subtitle: "You have ₹8 lakh for it today. Move these and watch the dots.",
    mode: "save",
    pot: "800000",
    monthly: "10000",
    sliders: [
      { key: "monthly", label: "SIP each month", min: "0", max: "50000", step: "1000", value: "10000", shown: "₹10,000" },
      { key: "years", label: "Buy it", min: "1", max: "10", step: "0.5", value: "4", shown: "in 4 years" },
      { key: "amount", label: "The down payment", min: "8", max: "50", step: "1", value: "20", shown: "₹20 lakh" },
    ],
    todayPricesNote: "",
  },
  car: {
    key: "car",
    label: "Car",
    lookingAt: "the car",
    title: "1,000 lives, from today to the car",
    question: "Can we buy the car without a loan?",
    subtitle: "You have ₹2 lakh for it today. Move these and watch the dots.",
    mode: "save",
    pot: "200000",
    monthly: "8000",
    sliders: [
      { key: "monthly", label: "SIP each month", min: "0", max: "50000", step: "1000", value: "8000", shown: "₹8,000" },
      { key: "years", label: "Buy it", min: "1", max: "10", step: "0.5", value: "3", shown: "in 3 years" },
      { key: "amount", label: "The price", min: "3", max: "20", step: "0.5", value: "6", shown: "₹6 lakh" },
    ],
    todayPricesNote: "",
  },
  retire: {
    key: "retire",
    label: "Retirement",
    lookingAt: "your retirement",
    title: "1,000 lives, after you stop work",
    question: "If I stop work, will the money last?",
    subtitle: "Say you stop with half in shares and half in steady funds. Your spending rises 6% a year.",
    mode: "spend",
    pot: "15000000",
    monthly: "0",
    sliders: [
      { key: "spend_monthly", label: "You spend each month, today’s prices", min: "20000", max: "200000", step: "5000", value: "60000", shown: "₹60,000" },
      { key: "years", label: "It must last", min: "10", max: "30", step: "1", value: "25", shown: "25 years" },
      { key: "pot", label: "Money when you stop", min: "50", max: "400", step: "5", value: "150", shown: "₹1.50 crore" },
    ],
    todayPricesNote: "",
  },
  all: {
    key: "all",
    label: "All together",
    lookingAt: "all your goals",
    title: "1,000 lives, all your goals at once",
    question: "Can we have all of it?",
    subtitle: "Alone, each goal may look fine. But it is the same money: ₹22 lakh today.",
    mode: "all",
    pot: "2200000",
    monthly: "33000",
    sliders: [],
    todayPricesNote: "",
  },
};

const EMPTY_LIVES: LivesOut = {
  total: 1000,
  reached: 0,
  columns: [],
  markers: [],
  tiles: [
    { label: "Lives that reach the goal", value: "—" },
    { label: "The middle life", value: "—" },
    { label: "1 in 10 do worse than", value: "—" },
  ],
  per_goal: [],
  sentence: "",
  help: null,
  months_of_history: 36,
};

function formatInr(n: number): string {
  const abs = Math.abs(Math.round(n));
  const str = String(abs);
  const last = str.slice(-3);
  const head = str.slice(0, -3);
  const formatted = head ? `${head.replace(/\B(?=(\d\d)+$)/g, ",")},${last}` : last;
  return `${n < 0 ? "−" : ""}₹${formatted}`;
}

function formatSliderShown(key: string, val: string): string {
  const num = Number(val) || 0;
  if (key === "monthly" || key === "spend_monthly") return formatInr(num);
  if (key === "years") return `${num} ${num === 1 ? "year" : "years"}`;
  if (key === "amount" || key === "pot") {
    return num >= 100 ? `₹${(num / 100).toFixed(2)} crore` : `₹${num} lakh`;
  }
  return val;
}

function draftFromTurn(turn: Turn, fallbackText: string): LivesOwnDraft {
  const rowsBlock = turn.blocks.find(b => b.type === "rows");
  const rows = rowsBlock && rowsBlock.type === "rows" ? rowsBlock.rows : [];
  const findRow = (prefix: string) => rows.find(r => r.label.toLowerCase().includes(prefix));
  const nameRow = findRow("name");
  const costRow = findRow("cost today");
  const whenRow = findRow("when");
  const byThenRow = findRow("cost by then");
  return {
    name: nameRow?.value || fallbackText.slice(0, 48),
    costToday: costRow?.value || "₹8 lakh",
    when: whenRow?.value || "in 3 years",
    costByThen: byThenRow?.value || "₹9.5 lakh",
    amount: costRow?.field || "800000",
    target_date: whenRow?.field || "2029-12-31",
  };
}

export function LivesView({ memberName = "Rohan", hidden = false, language = "en", onClose }: LivesViewProps) {
  const copy = MIRA_COPY[language];
  const [goals, setGoals] = useState<Goal[]>([]);
  const [activeKey, setActiveKey] = useState<string>("college");
  const [ownMode, setOwnMode] = useState<"ask" | "card" | undefined>(undefined);
  const [ownDraft, setOwnDraft] = useState<LivesOwnDraft | null>(null);
  const [ownGoalMeta, setOwnGoalMeta] = useState<ScenarioMeta | null>(null);

  const [sliderOverrides, setSliderOverrides] = useState<Record<string, Record<string, string>>>({});
  const [allSaving, setAllSaving] = useState<string>("33000");
  const [goalYearsDelta, setGoalYearsDelta] = useState<Record<string, number>>({});
  const [goalChecked, setGoalChecked] = useState<Record<string, boolean>>({});

  const [lives, setLives] = useState<LivesOut>(EMPTY_LIVES);
  const [stale, setStale] = useState(false);
  const [selectedLife, setSelectedLife] = useState<number | null>(null);
  const [oneLife, setOneLife] = useState<LivesOneLifeView | null>(null);

  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  useLayoutEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape" && !e.defaultPrevented) {
        e.preventDefault();
        onClose();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [onClose]);

  const scenarioMeta = useMemo(() => {
    if (activeKey === "own" && ownGoalMeta) return ownGoalMeta;
    return DEFAULT_SCENARIOS[activeKey] ?? DEFAULT_SCENARIOS.college;
  }, [activeKey, ownGoalMeta]);

  const currentSliders = useMemo(() => {
    const ov = sliderOverrides[activeKey] ?? {};
    return scenarioMeta.sliders.map(s => {
      const value = ov[s.key] ?? s.value;
      const shown = ov[s.key] ? formatSliderShown(s.key, value) : s.shown;
      return { ...s, value, shown };
    });
  }, [scenarioMeta.sliders, sliderOverrides, activeKey]);

  const buildLivesIn = useCallback(
    (key: string, overrides?: Record<string, string>, savingVal?: string): LivesIn => {
      const meta = key === "own" && ownGoalMeta ? ownGoalMeta : (DEFAULT_SCENARIOS[key] ?? DEFAULT_SCENARIOS.college);
      const ov = overrides ?? sliderOverrides[key] ?? {};
      const valOf = (k: string, def = "") => ov[k] ?? meta.sliders.find(s => s.key === k)?.value ?? def;

      if (meta.mode === "all") {
        const activeIds = goals.filter(g => g.kind !== "retirement" && (goalChecked[g.id] ?? g.on)).map(g => g.id);
        return {
          mode: "all",
          goal_ids: activeIds.length > 0 ? activeIds : ["college", "house", "car"],
          pot: meta.pot,
          monthly: savingVal ?? allSaving,
        };
      }
      if (meta.mode === "spend") {
        return {
          mode: "spend",
          goal_ids: [key],
          pot: String((Number(valOf("pot", "150")) || 150) * 100000),
          monthly: "0",
          spend_monthly: valOf("spend_monthly", "60000"),
          years: Number(valOf("years", "25")) || 25,
        };
      }
      return {
        mode: "save",
        goal_ids: [key],
        pot: meta.pot,
        monthly: valOf("monthly", meta.monthly),
        amount: String((Number(valOf("amount", "35")) || 35) * 100000),
        years: Number(valOf("years", "5.5")) || 5.5,
      };
    },
    [goals, goalChecked, sliderOverrides, allSaving, ownGoalMeta],
  );

  const fetchLives = useCallback(
    (key: string, overrides?: Record<string, string>, savingVal?: string) => {
      abortRef.current?.abort();
      const controller = new AbortController();
      abortRef.current = controller;
      const body = buildLivesIn(key, overrides, savingVal);
      void runLives(body, controller.signal)
        .then(res => {
          if (controller.signal.aborted) return;
          setLives(res);
          setStale(false);
        })
        .catch(() => {
          if (!controller.signal.aborted) setStale(false);
        });
    },
    [buildLivesIn],
  );

  useEffect(() => {
    const controller = new AbortController();
    void getGoals(controller.signal)
      .then(list => {
        if (!controller.signal.aborted) setGoals(list);
      })
      .catch(() => {});
    fetchLives("college");
    return () => {
      controller.abort();
      abortRef.current?.abort();
      if (debounceRef.current) clearTimeout(debounceRef.current);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps -- initial load only
  }, []);

  const handleSelectScenario = (key: string) => {
    setSelectedLife(null);
    setOneLife(null);
    if (key === "new") {
      setActiveKey("new");
      setOwnMode("ask");
      setOwnDraft(null);
      return;
    }
    setOwnMode(undefined);
    setActiveKey(key);
    fetchLives(key);
  };

  const scheduleLivesFetch = (key: string, nextOv?: Record<string, string>, nextSaving?: string) => {
    setStale(true);
    if (debounceRef.current) clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(() => {
      fetchLives(key, nextOv, nextSaving);
    }, SLIDER_DEBOUNCE_MS);
  };

  const handleSliderChange = (sliderKey: string, value: string) => {
    const nextOv = { ...(sliderOverrides[activeKey] ?? {}), [sliderKey]: value };
    setSliderOverrides(prev => ({ ...prev, [activeKey]: nextOv }));
    scheduleLivesFetch(activeKey, nextOv);
  };

  const handleSavingChange = (value: string) => {
    setAllSaving(value);
    scheduleLivesFetch("all", undefined, value);
  };

  const handleSelectLife = (lifeId: number) => {
    setSelectedLife(lifeId);
    const body = { ...buildLivesIn(activeKey), life: lifeId };
    void getOneLife(body)
      .then(res => {
        setOneLife({
          lead: res.sentence,
          big: res.points.length > 0 ? formatInr(Number(res.points[res.points.length - 1].y) || 0) : "—",
          points: res.points,
        });
      })
      .catch(() => {});
  };

  const handlePickPreset = (percentile: 50 | 500 | 950) => {
    const allIds = lives.columns.flatMap(c => c.life_ids);
    const targetId = allIds[Math.min(allIds.length - 1, percentile)] ?? percentile;
    handleSelectLife(targetId);
  };

  const handleSendOwn = (text: string) => {
    const controller = new AbortController();
    setActiveKey("new");
    setOwnMode("ask");
    void parseOwnGoal(text, { route: "/home", member_id: null }, language, controller.signal)
      .then(turn => {
        setOwnDraft(draftFromTurn(turn, text));
        setOwnMode("card");
      })
      .catch(() => {});
  };

  const handleConfirmOwn = () => {
    if (!ownDraft) return;
    const newGoal: Goal = {
      id: "own",
      kind: "own",
      name: ownDraft.name,
      amount_today: ownDraft.amount,
      target_date: ownDraft.target_date,
      movable: true,
      on: true,
    };
    const nextGoals = [...goals.filter(g => g.id !== "own"), newGoal];
    void saveGoals(nextGoals)
      .then(saved => setGoals(saved))
      .catch(() => setGoals(nextGoals));

    const lakh = Math.max(1, Math.round((Number(ownDraft.amount) || 800000) / 100000));
    setOwnGoalMeta({
      key: "own",
      label: ownDraft.name.length > 18 ? `${ownDraft.name.slice(0, 17).trim()}…` : ownDraft.name,
      lookingAt: `“${ownDraft.name}”`,
      title: `1,000 lives, from today to “${ownDraft.name}”`,
      question: `${ownDraft.name}: will we get there?`,
      subtitle: "You have nothing set aside for it yet. Move these and watch the dots.",
      mode: "save",
      pot: "0",
      monthly: "15000",
      sliders: [
        { key: "monthly", label: "SIP each month", min: "0", max: "50000", step: "1000", value: "15000", shown: "₹15,000" },
        { key: "years", label: "When", min: "1", max: "10", step: "0.5", value: "3", shown: ownDraft.when },
        { key: "amount", label: "The cost by then", min: "1", max: "50", step: "1", value: String(lakh), shown: ownDraft.costByThen },
      ],
      todayPricesNote: "",
    });
    setOwnMode(undefined);
    setActiveKey("own");
    fetchLives("own");
  };

  const scenarios: GoalScenario[] = useMemo(() => {
    const base: GoalScenario[] = [
      { key: "college", label: copy.livesCollege },
      { key: "house", label: copy.livesHouse },
      { key: "car", label: copy.livesCar },
      { key: "retire", label: copy.livesRetire },
    ];
    if (ownGoalMeta) {
      base.push({ key: "own", label: ownGoalMeta.label });
    }
    base.push({ key: "all", label: copy.livesAll }, { key: "new", label: copy.livesNew });
    return base;
  }, [copy, ownGoalMeta]);

  const allGoalRows: LivesGoalRow[] = useMemo(() => {
    if (lives.per_goal.length === 0) return [];
    return lives.per_goal.map(pg => {
      const g = goals.find(item => item.id === pg.goal_id);
      const movable = g ? g.movable : pg.goal_id !== "college";
      const on = goalChecked[pg.goal_id] ?? g?.on ?? true;
      const baseYears = pg.goal_id === "car" ? 3 : pg.goal_id === "house" ? 4 : 5.5;
      const yrs = Math.max(1, Math.min(10, baseYears + (goalYearsDelta[pg.goal_id] ?? 0)));
      return {
        goal_id: pg.goal_id,
        name: pg.name,
        label: `${pg.name}${g?.amount_today ? `, ${formatInr(Number(g.amount_today))}` : ""}`,
        when: `${yrs} ${yrs === 1 ? "year" : "years"}`,
        sub: on
          ? `Alone ${pg.alone}. With the rest ${pg.together}.${movable ? "" : " The date cannot move."}`
          : "Left out",
        movable,
        on,
        canSooner: yrs > 1,
        canLater: yrs < 10,
      };
    });
  }, [lives.per_goal, goals, goalChecked, goalYearsDelta]);

  const panelContent = (
    <div className="mira-shot mira-app mira-live" id="mira-lv-lives">
      <div className="mira-stage">
        <LivesPanel
          lookingAt={ownMode ? DEFAULT_SCENARIOS.all.lookingAt : scenarioMeta.lookingAt}
          memberName={memberName}
          question={ownMode === "card" && ownDraft ? ownDraft.name : ownMode === "ask" ? "What are you saving for?" : scenarioMeta.question}
          subtitle={ownMode === "card" ? "Did I get this right?" : ownMode === "ask" ? "Say it in your own words, with a rough cost and when." : scenarioMeta.subtitle}
          mode={scenarioMeta.mode}
          ownMode={ownMode}
          sliders={currentSliders}
          todayPricesNote={scenarioMeta.todayPricesNote}
          savingSlider={{
            key: "monthly",
            label: copy.livesSavingEachMonth,
            min: "0",
            max: "100000",
            step: "1000",
            value: allSaving,
            shown: formatInr(Number(allSaving) || 0),
          }}
          allGoals={allGoalRows}
          allHelp={lives.help}
          oneLife={oneLife}
          ownDraft={ownDraft}
          hidden={hidden}
          language={language}
          onClose={onClose}
          onSliderChange={handleSliderChange}
          onSavingChange={handleSavingChange}
          onToggleGoal={(goalId, checked) => {
            setGoalChecked(prev => ({ ...prev, [goalId]: checked }));
            fetchLives("all");
          }}
          onStepGoal={(goalId, delta) => {
            setGoalYearsDelta(prev => ({ ...prev, [goalId]: (prev[goalId] ?? 0) + delta }));
            fetchLives("all");
          }}
          onTryThat={() => {
            const next = String(Math.min(100000, (Number(allSaving) || 0) + 5000));
            setAllSaving(next);
            fetchLives("all", undefined, next);
          }}
          onPickPreset={handlePickPreset}
          onSendOwn={handleSendOwn}
          onConfirmOwn={handleConfirmOwn}
          onRedoOwn={() => {
            setOwnDraft(null);
            setOwnMode("ask");
          }}
        />
      </div>
    </div>
  );

  return (
    <>
      <div className="mira-shot mira-app" id="mira-lv-lives">
        <Dots
          title={ownMode ? DEFAULT_SCENARIOS.all.title : scenarioMeta.title}
          activeKey={activeKey}
          scenarios={scenarios}
          lives={lives}
          selectedLife={selectedLife}
          stale={stale}
          hidden={hidden}
          language={language}
          onSelectScenario={handleSelectScenario}
          onSelectLife={handleSelectLife}
        />
      </div>
      {typeof document !== "undefined" ? createPortal(panelContent, document.body) : panelContent}
    </>
  );
}
