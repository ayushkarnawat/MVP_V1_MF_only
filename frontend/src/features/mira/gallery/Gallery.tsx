import { MemoryRouter } from "react-router";
import { AnswerBlocks } from "../AnswerBlocks";
import { BriefingPopup } from "../BriefingPopup";
import { Composer } from "../Composer";
import { ContextChips } from "../ContextChips";
import { Dots } from "../lives/Dots";
import { LivesPanel } from "../lives/LivesPanel";
import { PanelHeader } from "../PanelHeader";
import { PitchCheck } from "../pitch/PitchCheck";
import { PromiseBook } from "../promises/PromiseBook";
import { StartView } from "../StartView";
import { Talk } from "../Talk";
import { Toast } from "../Toast";
import { WideSheetView } from "../WideSheet";
import type { GalleryCase, Mark } from "../uiTypes";
import { getGalleryCase } from "./cases";
import "../mira.css";
import "../mira-app.css";

const nothing = () => {};

const place = ([left, top, width, height]: Mark["box"]) => ({ left, top, width, height });

const NO_LIVES = { per_goal: [], help: null, try_that: null, sliders: [], note: null, missing: null, months_of_history: 36 };

/** One approved screen, drawn with the real components. The look check compares it with the picture. */
export function GalleryCaseView({ item, theme }: { item: GalleryCase; theme?: string }) {
  if (item.lives) {
    const l = item.lives;
    return (
      <div className="mira-shot mira-live" id="mira-lv-lives" data-theme={theme}>
        <div className="mira-stage">
          <Dots
            title={l.title}
            activeKey={l.activeKey}
            scenarios={[
              { key: "college", label: "College" },
              { key: "house", label: "House" },
              { key: "car", label: "Car" },
              { key: "retire", label: "Retirement" },
              { key: "all", label: "All together" },
              { key: "new", label: "+ Your own" },
            ]}
            lives={{ ...NO_LIVES, ...l.lives }}
            selectedLife={l.selectedLife}
            staticMode
            onSelectScenario={nothing}
            onSelectLife={nothing}
          />
          <LivesPanel
            lookingAt={l.lookingAt}
            memberName={l.memberName}
            question={l.question}
            subtitle={l.subtitle}
            mode={l.mode}
            ownMode={l.ownMode}
            sliders={l.sliders}
            todayPricesNote={l.todayPricesNote}
            savingSlider={l.savingSlider}
            allGoals={l.allGoals}
            allHelp={l.allHelp}
            oneLife={l.oneLife}
            ownExamples={l.ownExamples}
            ownRows={l.ownRows}
            staticMode
          />
          <button type="button" className="mira-pl mira-again" data-again="">
            Open it again
          </button>
        </div>
      </div>
    );
  }
  const isLiveOpen = item.name.startsWith("live-open-");
  const isPopupOnly = Boolean(item.popup) && !isLiveOpen;
  const bare = item.turns.length === 0 && !item.briefing && !item.sheet;
  const testVersion = item.turns.some(t => t.test_version);

  const renderPanel = (off = false) => (
    <aside className={off ? "mira-mp mira-nw mira-off" : "mira-mp mira-nw"} aria-label="Mira panel">
      <PanelHeader staticMode testVersion={testVersion} />
      <ContextChips chips={item.chips} staticMode />
      <div className="mira-body">
        {isLiveOpen ? (
          <div id="mira-opt" aria-live="polite">
            {item.turns.map(turn => (
              <div key={turn.id} className="mira-turn">
                <div className="mira-qq">{turn.question}</div>
                <AnswerBlocks blocks={turn.blocks} staticMode />
              </div>
            ))}
            {item.followUps && (
              <div className="mira-lgb mira-nx">
                {item.followUps.map((f, i) => (
                  <button key={i} type="button" className="mira-pl">
                    {f.label}
                  </button>
                ))}
              </div>
            )}
          </div>
        ) : item.talk ? (
          <Talk turns={item.turns} staticMode />
        ) : item.turns.length === 0 ? (
          <StartView
            staticMode
            userName={item.greetingName}
            briefing={item.briefing}
            suggestions={item.suggestions}
            onAsk={nothing}
          />
        ) : (
          item.turns.map(turn => (
            <div key={turn.id} className="mira-turn">
              <div className="mira-qq">{turn.question}</div>
              {item.brochure ? (
                <div className="mira-aa">
                  <div className="mira-ph2">
                    <div className="mira-bro">
                      <b>{item.brochure.title}</b>
                      <span>{item.brochure.headline}</span>
                      <small>{item.brochure.sub}</small>
                    </div>
                    <p>{item.brochure.note}</p>
                  </div>
                  <AnswerBlocks blocks={turn.blocks} bare staticMode />
                </div>
              ) : (
                <AnswerBlocks blocks={turn.blocks} staticMode />
              )}
            </div>
          ))
        )}
      </div>
      <Composer
        staticMode
        value=""
        placeholder={item.placeholder}
        onChange={nothing}
        onSend={nothing}
      />
    </aside>
  );

  return (
    <div
      className={item.name.startsWith("live-") ? "mira-shot mira-live" : "mira-shot"}
      id={item.name === "live-pitch-result" ? "mira-lv-pitch" : `mira-${item.name}`}
      data-theme={theme}
    >
      <div className="mira-stage">
        {item.highlightBox && <div className="mira-lit" style={place(item.highlightBox)} />}
        {item.fills?.map(fill => (
          <span key={fill.text} className="mira-fill mira-on mira-nw" style={{ left: fill.box[0], top: fill.box[1] }}>
            {fill.text}
          </span>
        ))}
        {item.pitch ? (
          <>
            <PitchCheck staticData={item.pitch} staticMode onClose={nothing} />
            {item.pitch.variant === "live" && (
              <button type="button" className="mira-pl mira-again" data-again="">
                Open it again
              </button>
            )}
          </>
        ) : item.promises ? (
          <MemoryRouter>
            <PromiseBook staticData={item.promises} staticMode />
          </MemoryRouter>
        ) : item.sheet ? (
          <WideSheetView sheet={item.sheet} staticMode onClose={nothing} />
        ) : isLiveOpen ? (
          <>
            <button type="button" className="mira-askb" id="mira-opb" aria-label="Ask Mira" />
            <div id="mira-opa">
              {item.popup && item.briefing ? <BriefingPopup briefing={item.briefing} pillsMarginTop={12} /> : null}
            </div>
            {renderPanel(Boolean(item.popup))}
            <button type="button" className="mira-pl mira-again" data-again="">
              Open it again
            </button>
          </>
        ) : isPopupOnly && item.briefing ? (
          <BriefingPopup briefing={item.briefing} staticMode noWrap />
        ) : bare ? (
          item.marks?.map(mark => (
            <div key={mark.box.join()} className="mira-bar mira-cg" style={place(mark.box)} />
          ))
        ) : (
          renderPanel()
        )}
        {item.toast && <Toast toast={item.toast} />}
      </div>
    </div>
  );
}

/** /__mira?case=m3&theme=dark, in a development build only. */
export function Gallery() {
  const params = new URLSearchParams(window.location.search);
  const item = getGalleryCase(params.get("case") ?? "m2");
  if (!item) return <p>No such screen.</p>;
  return <GalleryCaseView item={item} theme={params.get("theme") ?? undefined} />;
}
