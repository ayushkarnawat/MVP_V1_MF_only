import { MemoryRouter } from "react-router";
import { AnswerBlocks } from "../AnswerBlocks";
import { BriefingPopup } from "../BriefingPopup";
import { Composer } from "../Composer";
import { ContextChips } from "../ContextChips";
import { MIRA_COPY } from "../copy";
import { CloseIcon, MiraRingSvg, PlusIcon, SendIcon, VoiceIcon } from "../Icons";
import { LanguageMenu } from "../LanguageMenu";
import { Dots } from "../lives/Dots";
import { LivesPanel } from "../lives/LivesPanel";
import { PaperTile } from "../jobs/PaperTile";
import { PanelHeader } from "../PanelHeader";
import { CompareApps } from "../sheets/CompareApps";
import { MonthView } from "../sheets/MonthView";
import { OrderCheck } from "../sheets/OrderCheck";
import { PitchCheck } from "../pitch/PitchCheck";
import { PromiseBook } from "../promises/PromiseBook";
import { StartView } from "../StartView";
import { Talk } from "../Talk";
import { Toast } from "../Toast";
import { Heard } from "../voice/Heard";
import { TalkButton } from "../voice/TalkButton";
import { WideSheetView } from "../WideSheet";
import type { Paper } from "../types";
import type { GalleryCase, Mark } from "../uiTypes";
import { getGalleryCase } from "./cases";
import { LiveCircleDemo, LiveSayDemo } from "./LiveDemos";
import "../mira.css";
import "../mira-app.css";

const nothing = () => {};

const place = ([left, top, width, height]: Mark["box"]) => ({ left, top, width, height });

const NO_LIVES = { per_goal: [], help: null, try_that: null, sliders: [], note: null, missing: null, months_of_history: 36 };

const LIVE_DRAWER_BINS: { key: string; title: string; places: Paper["place"][] }[] = [
  { key: "port", title: "Portfolio", places: ["portfolio"] },
  { key: "vault", title: "Vault", places: ["vault"] },
  { key: "prop", title: "Gold and property", places: ["gold", "property"] },
  { key: "ask", title: "One question", places: ["question"] },
  { key: "out", title: "Left out", places: ["left_out"] },
];

/** One approved screen, drawn with the real components. The look check compares it with the picture. */
export function GalleryCaseView({ item, theme }: { item: GalleryCase; theme?: string }) {
  if (item.name === "live-circle-start" || item.name === "live-circle-circled" || item.name === "live-circle-handles") {
    return <LiveCircleDemo item={item} theme={theme} />;
  }
  if (item.name === "live-say-take-me-there") {
    return <LiveSayDemo item={item} theme={theme} />;
  }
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
  if (item.settingsShot) {
    const s = item.settingsShot;
    return (
      <div className="mira-shot" id="mira-m10" data-theme={theme}>
        <div className="mira-stage">
          <div className="mira-acard mira-nw" style={{ left: 500, top: 277, width: 916, height: 432 }}>
            <h4>Mira</h4>
            <p>What Mira may read and remember. Mira runs on Unifolio’s own server.</p>
            <div className="mira-two">
              <div>
                <h5>Mira may read</h5>
                <div className="mira-rw">
                  <span>
                    Your portfolio
                    <small>{s.portfolioAgreed}</small>
                  </span>
                  <span className="mira-tg mira-on"></span>
                </div>
                <div className="mira-rw">
                  <span>
                    Your Journal notes
                    <small>Quoted, never changed</small>
                  </span>
                  <span className="mira-tg mira-on"></span>
                </div>
                <div className="mira-rw">
                  <span>
                    Your Vault documents
                    <small>Off until you turn it on</small>
                  </span>
                  <span className="mira-tg"></span>
                </div>
                <div className="mira-rw">
                  <span>
                    {s.adults}
                    <small>Adults you can already see</small>
                  </span>
                  <span className="mira-tg mira-on"></span>
                </div>
                <div className="mira-rw">
                  <span>
                    Children
                    <small>Not available yet</small>
                  </span>
                  <span className="mira-q">Blocked</span>
                </div>
              </div>
              <div>
                <h5>Mira may remember</h5>
                <div className="mira-rw">
                  <span>
                    Save my chats
                    <small>Off unless you turn it on</small>
                  </span>
                  <span className="mira-tg"></span>
                </div>
                <div className="mira-rw">
                  <span>
                    Remember facts I confirm
                    <small>Mira asks before saving one</small>
                  </span>
                  <span className="mira-tg mira-on"></span>
                </div>
                {s.memories.map(m => (
                  <div key={m} className="mira-rw">
                    <span>{m}</span>
                    <span className="mira-q">{"Edit\u00a0 ·\u00a0 Delete"}</span>
                  </div>
                ))}
                <div className="mira-foot" style={{ marginTop: 16 }}>
                  <button className="mira-pl" type="button" tabIndex={-1}>Delete everything Mira remembers</button>
                  <button className="mira-pl" type="button" tabIndex={-1}>Stop using Mira</button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    );
  }
  if (item.adminShot) {
    const a = item.adminShot;
    return (
      <div className="mira-shot" id="mira-m11" data-theme={theme}>
        <div className="mira-stage">
          <svg style={{ position: "absolute", left: 23, top: 556, width: 17, height: 17 }} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="12" cy="12" r="8"></circle>
          </svg>
          <div className="mira-adm mira-nw">
            <div style={{ display: "flex", alignItems: "center", gap: 22 }}>
              <div style={{ flex: 1 }}>
                <h3>Mira</h3>
                <p style={{ margin: "2px 0 0", color: "var(--mira-ts)", maxWidth: "none" }}>{a.dateNote}</p>
              </div>
              {a.switches.map(sw => (
                <span key={sw.label} className="mira-sw">
                  {`${sw.label} `}
                  <span className={sw.on ? "mira-tg mira-on" : "mira-tg"}></span>
                </span>
              ))}
            </div>
            <div className="mira-tiles">
              {a.tiles.map(t => (
                <div key={t.label} className="mira-acard">
                  <p>{t.label}</p>
                  <b>{t.value}</b>
                </div>
              ))}
            </div>
            <div className="mira-cols">
              <div className="mira-acard">
                <h4>What people asked about</h4>
                <p style={{ marginBottom: 10 }}>Counts by skill. No question text is stored here.</p>
                {a.topics.map(t => (
                  <div key={t.label} className="mira-sk">
                    <span>{t.label}</span>
                    <span className="mira-t">
                      <i style={{ width: `${t.pct}%` }}></i>
                    </span>
                    <span>{t.count}</span>
                    <span style={{ color: "var(--mira-ts)", fontSize: 12.5 }}>{t.note}</span>
                  </div>
                ))}
              </div>
              <div>
                <div className="mira-acard" style={{ marginBottom: 14 }}>
                  <h4>Needs attention</h4>
                  {a.needs.map(n => (
                    <div key={n.title} className="mira-rw">
                      <span>
                        {n.title}
                        <small>{n.detail}</small>
                      </span>
                      <span className={n.warn ? "mira-wrp" : "mira-q"}>{n.badge}</span>
                    </div>
                  ))}
                </div>
                <div className="mira-acard">
                  <h4>Health</h4>
                  {a.health.map(h => (
                    <div key={h.label} className="mira-rw">
                      <span>
                        {h.label}
                        {h.sub && <small>{h.sub}</small>}
                      </span>
                      <span className={h.ok ? "mira-okp" : "mira-q"}>{h.value}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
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
        ) : item.say ? (
          item.turns.map(turn => (
            <div key={turn.id} className="mira-turn">
              <div className="mira-qq" id="mira-sq">{turn.question}</div>
              <div className="mira-res" id="mira-sres" aria-live="polite">
                {item.say?.savedTitle ? (
                  <>
                    <div className="mira-big">{item.say.savedTitle}</div>
                    <p>{item.say.savedText}</p>
                  </>
                ) : (
                  <>
                    <p><b>Is this right? I have filled the Add Gold form.</b></p>
                    {turn.blocks.map((b, bi) =>
                      b.type === "rows" && b.style === "fields" ? (
                        <div key={bi} className="mira-edt">
                          {b.rows.map((r, ri) => (
                            <div key={ri} className={r.warn ? "mira-w" : undefined}>
                              <small>{r.label}</small>
                              <b>{r.value}</b>
                            </div>
                          ))}
                        </div>
                      ) : null,
                    )}
                    <div className="mira-bt">
                      <button type="button" className="mira-go" data-ok="1">Add it</button>
                    </div>
                  </>
                )}
              </div>
            </div>
          ))
        ) : (
          item.turns.map(turn => (
            <div key={turn.id} className="mira-turn">
              {item.attachment && (
                <span className="mira-att">
                  <b>{item.attachment.badge}</b>
                  {item.attachment.name}
                </span>
              )}
              {item.heard && turn.heard ? (
                <Heard text={item.heard.text} chips={item.heard.chips} staticMode />
              ) : (
                <div className="mira-qq">{turn.question}</div>
              )}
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
        {item.say && (
          <>
            <h5>Or try one of these</h5>
            <div className="mira-bt" id="mira-sch">
              {item.say.examples.map(ex => (
                <button key={ex} type="button">{ex}</button>
              ))}
            </div>
          </>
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

  const rootId = item.pitch?.variant === "live"
    ? "mira-lv-pitch"
    : item.drawer && item.name.startsWith("live-")
    ? "mira-lv-drawer"
    : item.say
      ? "mira-lv-say"
      : item.orderLive
        ? "mira-lv-check"
        : `mira-${item.name}`;

  return (
    <div
      className={item.name.startsWith("live-") ? "mira-shot mira-live" : "mira-shot"}
      id={rootId}
      data-theme={theme}
    >
      <div className="mira-stage">
        {item.staticToast && (
          <div className="mira-toast mira-nw">
            <b>{item.staticToast.text}</b>
            <span>{item.staticToast.action}</span>
          </div>
        )}
        {item.phoneShot && <div className="mira-dim"></div>}
        {item.highlightBox && !item.brochure && <div className="mira-lit" style={place(item.highlightBox)} />}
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
        {item.pitch ? (
          <>
            <PitchCheck staticData={item.pitch} staticMode onClose={nothing} />
            {item.pitch.variant === "live" && (
              <button type="button" className="mira-pl mira-again" data-again="">
                Open it again
              </button>
            )}
          </>
        ) : item.drawer && item.job && !item.name.startsWith("live-") ? (
          <>
            <div className="mira-dim"></div>
            <section className="mira-ws mira-nw" aria-label={item.job.title}>
              <header>
                <MiraRingSvg />
                <div>
                  <div className="mira-n">{item.job.title}</div>
                  <div className="mira-d">Nothing is saved until you say yes</div>
                </div>
                <span className="mira-g"></span>
                <button className="mira-ib" type="button" tabIndex={-1} aria-hidden="true">
                  <CloseIcon />
                </button>
              </header>
              <div className="mira-wl">
                <h5>What you dropped</h5>
                <div className="mira-pile">
                  {item.job.papers.map((p, i) => (
                    <PaperTile key={p.id} paper={p} index={i} background={item.drawer?.pileBgs?.[i]} />
                  ))}
                </div>
                {item.drawer.pileMore && <p className="mira-sm">{item.drawer.pileMore}</p>}
              </div>
              <div className="mira-wr">
                <h5>Where they go</h5>
                <AnswerBlocks blocks={item.job.blocks} bare staticMode />
              </div>
            </section>
          </>
        ) : item.drawer && item.job ? (
          <>
            <div className="mira-dim"></div>
            <section className="mira-ws mira-nw" aria-label={item.job.title}>
              <header>
                <MiraRingSvg />
                <div>
                  <div className="mira-n">{item.job.title}</div>
                  <div className="mira-d">Nothing is saved until you say yes</div>
                </div>
                <span className="mira-g"></span>
                <button className="mira-ib" type="button" data-shut="" aria-label="Close">
                  <CloseIcon />
                </button>
              </header>
              <div className="mira-wl">
                <h5>What you dropped</h5>
                <div id="mira-pl">
                  {item.drawer.stage === "start" &&
                    item.job.papers.map((p, i) => (
                      <PaperTile key={p.id} paper={p} index={i} background={item.drawer?.pileBgs?.[i]} />
                    ))}
                </div>
              </div>
              <div className="mira-wr">
                <div className="mira-res" id="mira-dres" aria-live="polite">
                  {item.drawer.stage === "start" ? (
                    <p>{item.drawer.summaryText}</p>
                  ) : item.drawer.stage === "sorted" ? (
                    <>
                      <p>
                        <b>{item.drawer.summaryTitle}</b>
                        {` ${item.drawer.summaryText}`}
                      </p>
                      <div className="mira-bt">
                        {(item.drawer.choices ?? []).map(c => (
                          <button key={c} type="button" data-w={c.replace("’s", "")}>
                            {c}
                          </button>
                        ))}
                      </div>
                    </>
                  ) : (
                    <>
                      <div className="mira-big">{item.drawer.summaryTitle}</div>
                      <p>{item.drawer.summaryText}</p>
                    </>
                  )}
                </div>
                <div className="mira-bt">
                  <button
                    type="button"
                    className="mira-go"
                    id="mira-dgo"
                    hidden={item.drawer.stage !== "start"}
                  >
                    Give it all to Mira
                  </button>
                  <button
                    type="button"
                    id="mira-dundo"
                    hidden={item.drawer.stage === "start"}
                  >
                    Undo everything
                  </button>
                </div>
                <div id="mira-bins">
                  {item.drawer.stage !== "start" &&
                    LIVE_DRAWER_BINS.filter(b =>
                      item.job!.papers.some(p => b.places.includes(p.place)),
                    ).map(b => (
                      <div
                        key={b.key}
                        className="mira-bin mira-f"
                        data-b={b.key}
                        style={{ gridArea: b.key }}
                      >
                        <h4>{b.title}</h4>
                        {item.job!.papers
                          .filter(p => b.places.includes(p.place))
                          .map(p => {
                            const idx = item.job!.papers.indexOf(p);
                            return (
                              <PaperTile
                                key={p.id}
                                paper={p}
                                index={idx}
                                background={item.drawer?.pileBgs?.[idx]}
                                showNote
                              />
                            );
                          })}
                      </div>
                    ))}
                </div>
              </div>
            </section>
            <button type="button" className="mira-pl mira-again" data-again="">
              Open it again
            </button>
          </>
        ) : item.sheet?.sheet === "compare" ? (
          <>
            <div className="mira-dim"></div>
            <CompareApps sheet={item.sheet} staticMode onClose={nothing} />
          </>
        ) : item.sheet?.sheet === "order" ? (
          <>
            <div className="mira-dim"></div>
            <OrderCheck sheet={item.sheet} staticMode liveVariant={item.orderLive} onClose={nothing} />
            {item.orderLive && (
              <button type="button" className="mira-pl mira-again" data-again="">
                Open it again
              </button>
            )}
          </>
        ) : item.sheet?.sheet === "month" ? (
          <>
            <div className="mira-dim"></div>
            <MonthView sheet={item.sheet} staticMode onClose={nothing} />
          </>
        ) : item.promises ? (
          <MemoryRouter>
            <PromiseBook staticData={item.promises} staticMode />
          </MemoryRouter>
        ) : item.sheet ? (
          <WideSheetView sheet={item.sheet} staticMode onClose={nothing} />
        ) : item.say ? (
          <>
            {renderPanel()}
            <div id="mira-sgd"></div>
            <button type="button" className="mira-pl mira-again" data-again="">
              Open it again
            </button>
          </>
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
          <>
            {renderPanel()}
            {item.phoneShot && (
              <div className="mira-shotp">
                <div className="mira-sb"></div>
                <h5>{item.phoneShot.title}</h5>
                {item.phoneShot.rows.map(r => (
                  <div key={r.label} className="mira-rr">
                    <span>{r.label}</span>
                    <b>{r.value}</b>
                  </div>
                ))}
                <small>{item.phoneShot.badge}</small>
              </div>
            )}
          </>
        )}
        {item.highlightBox && item.brochure && <div className="mira-lit" style={place(item.highlightBox)} />}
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
