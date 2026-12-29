import { type CSSProperties, useState } from "react";
import { MIRA_COPY } from "../copy";
import { SendIcon } from "../Icons";
import { PanelHeader } from "../PanelHeader";
import type { Lang, Slider } from "../types";
import type { LivesGoalRow, LivesOneLifeView, LivesOwnDraft } from "../uiTypes";
import { AllGoals } from "./AllGoals";
import { OneLife } from "./OneLife";
import { OwnGoal } from "./OwnGoal";

export interface LivesPanelProps {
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
  allHelp?: string | null;
  hideTryThat?: boolean;
  oneLife?: LivesOneLifeView | null;
  ownDraft?: LivesOwnDraft | null;
  hidden?: boolean;
  staticMode?: boolean;
  language?: Lang;
  onClose?: () => void;
  onSliderChange?: (key: string, value: string) => void;
  onSavingChange?: (value: string) => void;
  onToggleGoal?: (goalId: string, checked: boolean) => void;
  onStepGoal?: (goalId: string, delta: -1 | 1) => void;
  onTryThat?: () => void;
  onPickPreset?: (percentile: 50 | 500 | 950) => void;
  onSendOwn?: (text: string) => void;
  onConfirmOwn?: () => void;
  onRedoOwn?: () => void;
}

const SLIDER_IDS = [
  { label: "mira-ll1", val: "mira-lsv", input: "mira-ls" },
  { label: "mira-ll2", val: "mira-lyv", input: "mira-ly" },
  { label: "mira-ll3", val: "mira-lgv2", input: "mira-lg" },
] as const;

function maskMoney(text: string, hidden: boolean): string {
  return hidden ? text.replace(/₹[\d.,]+(?:\s*(?:lakh|crore))?/g, "••••") : text;
}

export function LivesPanel({
  lookingAt,
  memberName,
  question,
  subtitle,
  mode,
  ownMode,
  sliders,
  todayPricesNote = "",
  savingSlider,
  allGoals = [],
  allHelp = null,
  hideTryThat = false,
  oneLife = null,
  ownDraft = null,
  hidden = false,
  staticMode = false,
  language = "en",
  onClose,
  onSliderChange,
  onSavingChange,
  onToggleGoal,
  onStepGoal,
  onTryThat,
  onPickPreset,
  onSendOwn,
  onConfirmOwn,
  onRedoOwn,
}: LivesPanelProps) {
  const copy = MIRA_COPY[language];
  const [draftInput, setDraftInput] = useState("");
  const isOwn = Boolean(ownMode);

  return (
    <aside className="mira-mp mira-nw" aria-label={copy.panelAriaLabel}>
      <PanelHeader language={language} staticMode={staticMode} onClose={onClose} />
      <div className="mira-look">
        {`${copy.lookingAt} `}
        <span id="mira-lvp">{lookingAt}</span>
        {copy.forWord}
        <button type="button" tabIndex={-1}>
          {memberName}
        </button>
      </div>
      <div className="mira-body">
        <div className="mira-qq" id="mira-lvq" aria-live="polite">
          {question}
        </div>
        <p style={{ margin: "0 0 6px" }} id="mira-lvd">
          {maskMoney(subtitle, hidden)}
        </p>
        <div id="mira-lvs" className={isOwn ? "mira-off" : undefined}>
          <div id="mira-lvr" className={mode === "all" ? "mira-off" : undefined}>
            {sliders.slice(0, 3).map((s, idx) => {
              const ids = SLIDER_IDS[idx];
              const minN = Number(s.min) || 0;
              const maxN = Number(s.max) || 100;
              const curN = Number(s.value) || minN;
              const pct = maxN > minN ? ((curN - minN) / (maxN - minN)) * 100 : 0;
              return (
                <label key={s.key}>
                  <span id={ids.label}>{s.label}</span>{" "}
                  <b id={ids.val}>{maskMoney(s.shown, hidden)}</b>
                  <input
                    type="range"
                    id={ids.input}
                    min={s.min}
                    max={s.max}
                    step={s.step}
                    value={s.value}
                    tabIndex={staticMode ? -1 : undefined}
                    style={{ "--f": `${pct}%`, "--mira-f": `${pct}%` } as CSSProperties}
                    onChange={e => onSliderChange?.(s.key, e.target.value)}
                  />
                </label>
              );
            })}
            <p className="mira-sm" id="mira-lnow">
              {todayPricesNote ? maskMoney(todayPricesNote, hidden) : ""}
            </p>
          </div>
          <AllGoals
            active={mode === "all"}
            savingValue={savingSlider?.value ?? "33000"}
            savingShown={savingSlider?.shown ?? ""}
            goals={allGoals}
            help={allHelp}
            hideTryThat={hideTryThat}
            hidden={hidden}
            staticMode={staticMode}
            language={language}
            onSavingChange={onSavingChange}
            onToggleGoal={onToggleGoal}
            onStepGoal={onStepGoal}
            onTryThat={onTryThat}
          />
          <OneLife oneLife={oneLife} hidden={hidden} language={language} />
          <div className="mira-bt" id="mira-lb">
            <button type="button" data-p="50" tabIndex={staticMode ? -1 : undefined} onClick={() => onPickPreset?.(50)}>
              {copy.livesUnlucky}
            </button>
            <button type="button" data-p="500" tabIndex={staticMode ? -1 : undefined} onClick={() => onPickPreset?.(500)}>
              {copy.livesMiddling}
            </button>
            <button type="button" data-p="950" tabIndex={staticMode ? -1 : undefined} onClick={() => onPickPreset?.(950)}>
              {copy.livesLucky}
            </button>
          </div>
        </div>
        <OwnGoal
          active={isOwn}
          draft={ownDraft}
          hidden={hidden}
          language={language}
          onExample={text => onSendOwn?.(text)}
          onConfirm={onConfirmOwn}
          onRedo={onRedoOwn}
        />
      </div>
      <div className="mira-cmp">
        <form
          onSubmit={e => {
            e.preventDefault();
            const text = draftInput.trim();
            if (!staticMode && text) {
              setDraftInput("");
              onSendOwn?.(text);
            }
          }}
        >
          <input
            id="mira-lvi"
            autoComplete="off"
            aria-label={copy.livesInputPlaceholder}
            placeholder={copy.livesInputPlaceholder}
            value={draftInput}
            readOnly={staticMode}
            tabIndex={staticMode ? -1 : undefined}
            onChange={e => setDraftInput(e.target.value)}
          />
          <button
            className="mira-send"
            type={staticMode ? "button" : "submit"}
            id="mira-lvg"
            tabIndex={staticMode ? -1 : undefined}
            aria-label={copy.sendAriaLabel}
          >
            <SendIcon />
          </button>
        </form>
      </div>
    </aside>
  );
}
