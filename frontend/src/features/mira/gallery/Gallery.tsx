import { AnswerBlocks } from "../AnswerBlocks";
import { Composer } from "../Composer";
import { ContextChips } from "../ContextChips";
import { PanelHeader } from "../PanelHeader";
import { StartView } from "../StartView";
import { Toast } from "../Toast";
import type { GalleryCase, Mark } from "../uiTypes";
import { getGalleryCase } from "./cases";
import { LiveCircleDemo, LiveSayDemo } from "./LiveDemos";
import "../mira.css";
import "../mira-app.css";

const nothing = () => {};

const place = ([left, top, width, height]: Mark["box"]) => ({ left, top, width, height });

/** One approved screen, drawn with the real components. The look check compares it with the picture. */
export function GalleryCaseView({ item, theme }: { item: GalleryCase; theme?: string }) {
  if (item.name === "live-circle-start" || item.name === "live-circle-circled" || item.name === "live-circle-handles") {
    return <LiveCircleDemo item={item} theme={theme} />;
  }
  if (item.name === "live-say-take-me-there") {
    return <LiveSayDemo item={item} theme={theme} />;
  }
  const bare = item.turns.length === 0 && !item.briefing;
  return (
    <div
      className={item.name.startsWith("live-") ? "mira-shot mira-live" : "mira-shot"}
      id={`mira-${item.name}`}
      data-theme={theme}
    >
      <div className="mira-stage">
        {item.highlightBox && <div className="mira-lit" style={place(item.highlightBox)} />}
        {item.lasso && (
          <svg className="mira-las" viewBox="0 0 988 900">
            <path
              style={item.lasso.dashed ? { fill: "none", strokeDasharray: "3 11" } : undefined}
              d={item.lasso.d}
            />
          </svg>
        )}
        {item.pointer && (
          <svg className="mira-ptr" style={{ left: item.pointer.left, top: item.pointer.top }} viewBox="0 0 24 24">
            <path d={item.pointer.d ?? "M4 2l15 11-7 1-4 7z"} />
          </svg>
        )}
        {item.tip && (
          <span className="mira-tipx" style={{ left: item.tip.left, top: item.tip.top }}>
            {item.tip.text}
          </span>
        )}
        {item.fills?.map(fill => (
          <span key={fill.text} className="mira-fill mira-on mira-nw" style={{ left: fill.box[0], top: fill.box[1] }}>
            {fill.text}
          </span>
        ))}
        {bare ? (
          item.marks?.map(mark => (
            <div key={mark.box.join()} className="mira-bar mira-cg" style={place(mark.box)} />
          ))
        ) : (
          <aside className="mira-mp mira-nw" aria-label="Mira panel">
            <PanelHeader staticMode />
            <ContextChips chips={item.chips} staticMode />
            <div className="mira-body">
              {item.turns.length === 0 ? (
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
