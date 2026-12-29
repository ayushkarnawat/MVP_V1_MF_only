import { AnswerBlocks } from "../AnswerBlocks";
import { BriefingPopup } from "../BriefingPopup";
import { Composer } from "../Composer";
import { ContextChips } from "../ContextChips";
import { MIRA_COPY } from "../copy";
import { CloseIcon, MiraRingSvg, PlusIcon, SendIcon, VoiceIcon } from "../Icons";
import { LanguageMenu } from "../LanguageMenu";
import { Dots } from "../lives/Dots";
import { LivesPanel } from "../lives/LivesPanel";
import { PanelHeader } from "../PanelHeader";
import { StartView } from "../StartView";
import { Talk } from "../Talk";
import { Toast } from "../Toast";
import { Heard } from "../voice/Heard";
import { TalkButton } from "../voice/TalkButton";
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
  if (item.liveLang) {
    const ll = item.liveLang;
    const copy = MIRA_COPY[ll.lang];
    return (
      <div className="mira-shot mira-live" id="mira-lv-lang" data-theme={theme}>
        <div className="mira-stage">
          <aside className="mira-mp mira-nw" aria-label="Mira panel">
            <div className="mira-mh">
              <MiraRingSvg />
              <div>
                <div className="mira-n">{copy.name}</div>
                <div className="mira-d" id="mira-lgd" lang={ll.lang}>{copy.subtitle}</div>
              </div>
              <span className="mira-g"></span>
              <button className="mira-ib" type="button" tabIndex={-1} aria-hidden="true"><VoiceIcon /></button>
              <button className="mira-ib" type="button" tabIndex={-1} aria-hidden="true"><PlusIcon /></button>
              <button className="mira-ib" type="button" data-shut="" aria-label="Close Mira"><CloseIcon /></button>
            </div>
            <div className="mira-look">
              <span id="mira-lgh" lang={ll.lang}>{ll.lookingAt}</span>
              <span className="mira-lgm">
                <label>
                  <span className="mira-vh" id="mira-lgl" lang={ll.lang}>{copy.languageLabel}</span>
                  <select id="mira-lgs" value={ll.lang} onChange={nothing}>
                    <option value="en">English</option>
                    <option value="hi">हिन्दी</option>
                  </select>
                </label>
              </span>
            </div>
            <div className="mira-body">
              <div className="mira-qq" id="mira-lgqq" lang={ll.lang}>{ll.question}</div>
              <div className="mira-res" id="mira-lga" aria-live="polite" lang={ll.lang}>
                <p className="mira-big mira-sm2">{ll.lead}</p>
                {ll.rows.map((r, i) => (
                  <div key={i} className="mira-lgr">
                    <span>{r.label}</span>
                    <b>{r.value}</b>
                  </div>
                ))}
                <p className="mira-sm">{ll.check}</p>
              </div>
              <div className="mira-bt" id="mira-lgq" lang={ll.lang}>
                {ll.buttons.map((b, i) => (
                  <button key={i} type="button" data-q={i} aria-pressed={i === 0 ? "true" : "false"}>
                    {b}
                  </button>
                ))}
              </div>
            </div>
            <div className="mira-cmp">
              <form onSubmit={e => e.preventDefault()}>
                <input id="mira-lgi" autoComplete="off" aria-label="Ask about your money" placeholder={item.placeholder} />
                <button className="mira-send" type="submit" id="mira-lgg" aria-label="Send">
                  <SendIcon />
                </button>
              </form>
            </div>
          </aside>
          <button type="button" className="mira-pl mira-again" data-again="">Open it again</button>
        </div>
      </div>
    );
  }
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
      <PanelHeader staticMode language={item.language} testVersion={testVersion} />
      <ContextChips
        chips={item.chips}
        language={item.language}
        staticMode
        languageMenu={
          item.languageMenuOpen ? (
            <LanguageMenu language={item.language ?? "en"} staticMode defaultOpen />
          ) : undefined
        }
      />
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
              {item.heard && turn.heard ? (
                <Heard text={item.heard.text} chips={item.heard.chips} staticMode />
              ) : (
                <div className="mira-qq">{turn.question}</div>
              )}
              <AnswerBlocks blocks={turn.blocks} staticMode />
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
      id={`mira-${item.name}`}
      data-theme={theme}
    >
      <div className="mira-stage">
        {item.highlightBox && <div className="mira-lit" style={place(item.highlightBox)} />}
        {item.fills?.map(fill => (
          <span key={fill.text} className="mira-fill mira-on mira-nw" style={{ left: fill.box[0], top: fill.box[1] }}>
            {fill.text}
          </span>
        ))}
        {item.sheet ? (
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
        {item.talkButton && <TalkButton staticMode />}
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
