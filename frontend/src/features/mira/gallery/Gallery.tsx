import { AnswerBlocks } from "../AnswerBlocks";
import { Composer } from "../Composer";
import { ContextChips } from "../ContextChips";
import { PanelHeader } from "../PanelHeader";
import { StartView } from "../StartView";
import { Toast } from "../Toast";
import type { Mark } from "../types";
import { GALLERY_CASES } from "./cases";
import "../mira.css";

function renderMark(mark: Mark, index: number) {
  const [left, top, width, height] = mark.box;
  if (mark.kind === "lit") {
    return (
      <div
        key={index}
        className="mira-lit"
        style={{ left: `${left}px`, top: `${top}px`, width: `${width}px`, height: `${height}px` }}
      />
    );
  }
  if (mark.kind === "fill") {
    return (
      <span
        key={index}
        className="mira-fill mira-on mira-nw"
        style={{ left: `${left}px`, top: `${top}px` }}
      >
        {mark.label}
      </span>
    );
  }
  return null;
}

export function Gallery() {
  const params = typeof window !== "undefined" ? new URLSearchParams(window.location.search) : null;
  const caseName = params?.get("case") ?? "m2";
  const theme = params?.get("theme");
  const active = GALLERY_CASES.find((c) => c.name === caseName) ?? GALLERY_CASES[0];
  const isLive = active.name.startsWith("live-");

  return (
    <div
      className={`mira-shot${isLive ? " mira-live" : ""}`}
      id={`mira-${active.name}`}
      data-theme={theme === "dark" ? "dark" : undefined}
    >
      <div className="mira-stage">
        {active.name === "m1" ? (
          <div
            className="mira-bar mira-cg"
            style={{ left: "248px", top: "20px", width: "475px", height: "44px" }}
          />
        ) : (
          <>
            {active.marks?.map((m, i) => renderMark(m, i))}
            <aside className="mira-mp mira-nw" aria-label="Mira panel">
              <PanelHeader />
              <ContextChips chips={active.chips} />
              <div className="mira-body">
                {active.turns.length === 0 ? (
                  <StartView
                    name="Rohan"
                    briefing={active.briefing}
                    suggestions={[
                      "Why did my total change this month?",
                      "How is our money split?",
                      "Which fund moved the most today?",
                    ]}
                    onAsk={() => {}}
                  />
                ) : (
                  active.turns.map((turn) => (
                    <div key={turn.id} className="mira-turn">
                      <div className="mira-qq">{turn.question}</div>
                      <AnswerBlocks blocks={turn.blocks} />
                    </div>
                  ))
                )}
              </div>
              <Composer
                lang={active.turns[0]?.language ?? "en"}
                hasTurns={active.turns.length > 0}
                onSend={() => {}}
              />
            </aside>
            {active.toast && (
              <Toast
                text={active.toast.text}
                undoLabel={active.toast.undoLabel}
                onUndo={active.toast.onUndo}
              />
            )}
          </>
        )}
      </div>
    </div>
  );
}

export default Gallery;
