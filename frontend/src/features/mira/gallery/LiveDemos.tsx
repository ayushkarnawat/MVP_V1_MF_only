import type { CSSProperties } from "react";
import { CloseIcon, MiraRingSvg, NewChatIcon, SendArrowIcon, VoiceIcon } from "../Icons";
import type { GalleryCase } from "../uiTypes";

const ALPHA_PATH =
  "M46.0 159.9L59.8 156.7L73.6 155.1L87.4 156.4L101.2 148.6L115.0 145.8L128.8 141.7L142.6 138.2L156.4 134.7L170.2 133.3L184.0 132.7L197.8 126.2L211.6 126.6L225.4 124.0L239.2 119.0L252.9 111.0L266.7 108.4L280.5 109.4L294.3 108.8L308.1 101.9L321.9 96.6L335.7 91.8L349.5 87.9L363.3 87.0L377.1 85.2L390.9 77.3L404.7 79.3L418.5 78.9L432.3 73.7L446.1 66.7L459.9 68.7L473.7 86.1L487.5 96.9L501.3 111.9L515.1 131.6L528.9 144.9L542.7 154.0L556.5 152.2L570.3 143.8L584.1 145.5L597.9 139.2L611.7 131.7L625.5 122.5L639.3 121.0L653.1 121.0L666.8 113.4L680.6 104.0L694.4 97.0L708.2 86.6L722.0 78.6L735.8 75.3L749.6 74.1L763.4 68.4L777.2 70.2L791.0 60.1L804.8 51.4L818.6 48.9L832.4 39.5L846.2 41.8L860.0 35.0";
const BEACON_PATH =
  "M46.0 243.1L59.8 240.4L73.6 236.3L87.4 233.9L101.2 228.1L115.0 226.4L128.8 219.7L142.6 212.2L156.4 210.6L170.2 204.9L184.0 202.4L197.8 202.8L211.6 205.1L225.4 207.4L239.2 213.3L252.9 226.3L266.7 236.7L280.5 245.0L294.3 243.9L308.1 241.9L321.9 243.5L335.7 242.4L349.5 243.3L363.3 240.3L377.1 237.5L390.9 231.0L404.7 232.6L418.5 225.5L432.3 218.2L446.1 213.0L459.9 209.9L473.7 208.8L487.5 202.6L501.3 198.6L515.1 196.1L528.9 195.7L542.7 192.9L556.5 193.0L570.3 185.5L584.1 182.3L597.9 175.2L611.7 176.6L625.5 177.7L639.3 170.1L653.1 165.4L666.8 165.2L680.6 158.9L694.4 157.8L708.2 150.9L722.0 148.4L735.8 145.6L749.6 146.0L763.4 147.9L777.2 141.8L791.0 134.8L804.8 134.8L818.6 129.0L832.4 128.2L846.2 121.1L860.0 119.1";
const FOXTROT_PATH =
  "M46.0 395.6L59.8 397.0L73.6 398.3L87.4 396.0L101.2 395.5L115.0 391.3L128.8 390.7L142.6 387.7L156.4 382.2L170.2 380.2L184.0 376.3L197.8 376.6L211.6 373.4L225.4 371.4L239.2 371.2L252.9 370.9L266.7 368.9L280.5 365.8L294.3 364.1L308.1 363.4L321.9 361.4L335.7 359.2L349.5 360.0L363.3 356.9L377.1 352.3L390.9 350.1L404.7 347.5L418.5 347.5L432.3 343.2L446.1 341.9L459.9 342.9L473.7 340.1L487.5 338.8L501.3 339.0L515.1 336.6L528.9 331.0L542.7 329.5L556.5 330.0L570.3 325.0L584.1 319.9L597.9 315.6L611.7 315.5L625.5 315.0L639.3 325.2L653.1 334.7L666.8 339.1L680.6 345.2L694.4 352.3L708.2 350.8L722.0 348.5L735.8 346.7L749.6 342.6L763.4 344.3L777.2 339.8L791.0 335.3L804.8 336.9L818.6 332.4L832.4 330.2L846.2 327.0L860.0 328.8";

const ALPHA_LASSO =
  "M570.2 110.4L571.7 118.9L570.9 126.8L567.6 133.9L561.7 140.0L553.7 144.8L544.5 148.4L534.7 150.9L525.0 152.4L515.7 153.2L506.5 153.4L497.3 153.0L487.8 152.0L478.1 150.1L468.4 147.2L459.5 143.2L452.3 137.9L447.3 131.5L444.9 124.0L445.0 115.8L447.2 107.4L450.6 99.1L454.8 91.4L459.2 84.6L464.0 79.0L469.4 74.7L475.9 71.5L483.7 69.4L493.0 68.1L503.3 67.5L514.0 67.5L524.3 68.2L533.4 69.5L541.2 71.8L547.5 75.0L552.8 79.5L557.6 85.2L562.0 92.1L566.1 99.8L569.5 108.2L571.5 116.6";

const FOXTROT_LASSO =
  "M371.1 308.0L371.1 308.0L368.6 325.0L361.2 340.9L349.5 354.8L334.0 365.7L315.9 373.1L296.1 376.4L276.0 375.5L256.8 370.4L239.7 361.4L225.7 349.1L215.8 334.2L210.5 317.7L210.2 300.6L214.8 283.9L224.2 268.8L237.6 256.1L254.4 246.6L273.4 240.9L293.4 239.4L313.3 242.2L331.7 249.1L347.6 259.6L359.9 273.1L367.9 288.8L371.1 305.7L369.2 322.8";

function LivePanelHeader() {
  return (
    <div className="mira-mh">
      <MiraRingSvg />
      <div>
        <div className="mira-n">Mira</div>
        <div className="mira-d">AI, not an adviser</div>
      </div>
      <span className="mira-g"></span>
      <button className="mira-ib" type="button" tabIndex={-1} aria-hidden="true">
        <VoiceIcon />
      </button>
      <button className="mira-ib" type="button" tabIndex={-1} aria-hidden="true">
        <NewChatIcon />
      </button>
      <button className="mira-ib" type="button" data-shut="" aria-label="Close Mira">
        <CloseIcon />
      </button>
    </div>
  );
}

export function LiveCircleDemo({ item, theme }: { item: GalleryCase; theme?: string }) {
  const circled = item.name === "live-circle-circled";
  return (
    <div className="mira-shot mira-live" id="mira-lv-circle" data-theme={theme}>
      <div className="mira-stage">
        <div className="mira-crd">
          <h4>Your funds, week by week</h4>
          <p>Draw a circle around any fall or rise</p>
          <svg
            id="mira-cz"
            viewBox="0 0 880 440"
            role="img"
            aria-label="Value of three sample funds over 60 weeks. Draw on it, or use the buttons and sliders in the Mira panel."
          >
            <line x1="46" x2="860" y1="361.25" y2="361.25" stroke="var(--mira-line)" />
            <text x="2" y="365.25">1.6 L</text>
            <line x1="46" x2="860" y1="263.75" y2="263.75" stroke="var(--mira-line)" />
            <text x="2" y="267.75">2.0 L</text>
            <line x1="46" x2="860" y1="166.24999999999994" y2="166.24999999999994" stroke="var(--mira-line)" />
            <text x="2" y="170.24999999999994">2.4 L</text>
            <line x1="46" x2="860" y1="68.74999999999989" y2="68.74999999999989" stroke="var(--mira-line)" />
            <text x="2" y="72.74999999999989">2.7 L</text>
            <text x="46" y="432" textAnchor="middle">Nov 2025</text>
            <text x="252.94915254237287" y="432" textAnchor="middle">Feb 2026</text>
            <text x="459.89830508474574" y="432" textAnchor="middle">Jun 2026</text>
            <text x="666.8474576271186" y="432" textAnchor="middle">Sept 2026</text>
            <text x="860" y="432" textAnchor="end">Dec 2026</text>
            <g id="mira-czh">
              {circled ? (
                <>
                  <rect x="211.5593220338983" y="12" width="151.7627118644068" height="398" fill="#22C55E" opacity=".12" />
                  <circle cx="211.5593220338983" cy="373.44086450623274" r="6" fill="#C2410C" />
                  <circle cx="363.3220338983051" cy="356.8640852486331" r="6" fill="#C2410C" />
                </>
              ) : (
                <>
                  <rect x="446.10169491525426" y="12" width="96.57627118644064" height="398" fill="#22C55E" opacity=".12" />
                  <circle cx="446.10169491525426" cy="66.67876881250595" r="6" fill="#16A34A" />
                  <circle cx="542.6779661016949" cy="153.98387375779902" r="6" fill="#16A34A" />
                </>
              )}
            </g>
            <path fill="none" strokeWidth="2.6" stroke="#16A34A" d={ALPHA_PATH} />
            <path fill="none" strokeWidth="2.6" stroke="#2563EB" d={BEACON_PATH} />
            <path fill="none" strokeWidth="2.6" stroke="#C2410C" d={FOXTROT_PATH} />
            <path
              id="mira-czl"
              fill="rgba(34,197,94,.14)"
              stroke="#22C55E"
              strokeWidth="3.5"
              strokeLinecap="round"
              d={circled ? FOXTROT_LASSO : ALPHA_LASSO}
            />
          </svg>
          <div className="mira-bt" id="mira-czk">
            <button type="button" data-l="0" aria-pressed={!circled}>
              <span style={{ color: "#16A34A" }}>●</span> Alpha Flexi Cap
            </button>
            <button type="button" data-l="1" aria-pressed={false}>
              <span style={{ color: "#2563EB" }}>●</span> Beacon Large Cap
            </button>
            <button type="button" data-l="2" aria-pressed={circled}>
              <span style={{ color: "#C2410C" }}>●</span> Foxtrot Gold
            </button>
          </div>
        </div>
        <aside className="mira-mp mira-nw" aria-label="Mira panel">
          <LivePanelHeader />
          <div className="mira-look">
            {"Looking at a circle on your funds for "}
            <button type="button" tabIndex={-1}>all</button>
          </div>
          <div className="mira-body">
            <div className="mira-qq">What happened here?</div>
            <div className="mira-res" id="mira-czr" aria-live="polite">
              {circled ? (
                <>
                  <p>Foxtrot Gold, 26 Jan 2026 to 13 Apr 2026</p>
                  <div className="mira-big" style={{ color: "var(--mira-accent)" }}>
                    +₹6,321 <span style={{ fontSize: 18 }}>(4.0%)</span>
                  </div>
                  <p>It went from ₹1,57,842 to ₹1,64,163.</p>
                </>
              ) : (
                <>
                  <p>Alpha Flexi Cap, 25 May 2026 to 13 Jul 2026</p>
                  <div className="mira-big" style={{ color: "var(--mira-red)" }}>
                    −₹33,290 <span style={{ fontSize: 18 }}>(−12.1%)</span>
                  </div>
                  <p>It went from ₹2,74,812 to ₹2,41,522. It was back to the earlier value by 16 Nov 2026.</p>
                </>
              )}
            </div>
            <h5 style={{ marginTop: 16 }}>Not what you meant? Move either end.</h5>
            <div className="mira-grid2">
              <label>
                {"From "}
                <b id="mira-czav">{circled ? "26 Jan 2026" : "25 May 2026"}</b>
                <input
                  type="range"
                  id="mira-cza"
                  min="0"
                  max="59"
                  defaultValue="30"
                  style={{ "--f": circled ? "20.33898305084746%" : "49.152542372881356%" } as CSSProperties}
                />
              </label>
              <label>
                {"To "}
                <b id="mira-czbv">{circled ? "13 Apr 2026" : "13 Jul 2026"}</b>
                <input
                  type="range"
                  id="mira-czb"
                  min="0"
                  max="59"
                  defaultValue="37"
                  style={{ "--f": circled ? "38.983050847457626%" : "61.016949152542374%" } as CSSProperties}
                />
              </label>
            </div>
            <div className="mira-bt">
              <button type="button" className="mira-go" id="mira-cze">Circle one for me</button>
            </div>
          </div>
          <div className="mira-cmp">
            <form onSubmit={e => e.preventDefault()}>
              <input id="mira-czi" autoComplete="off" aria-label="Ask about this part" placeholder="Ask about this part" />
              <button className="mira-send" type="submit" id="mira-czg" aria-label="Send">
                <SendArrowIcon />
              </button>
            </form>
          </div>
        </aside>
        <button type="button" className="mira-pl mira-again" data-again="">Open it again</button>
      </div>
    </div>
  );
}

export function LiveSayDemo({ theme }: { item: GalleryCase; theme?: string }) {
  return (
    <div className="mira-shot mira-live" id="mira-lv-say" data-theme={theme}>
      <div className="mira-stage">
        <aside className="mira-mp mira-nw" aria-label="Mira panel">
          <LivePanelHeader />
          <div className="mira-look">
            {"Looking at Folio health for "}
            <button type="button" tabIndex={-1}>all</button>
          </div>
          <div className="mira-body">
            <div className="mira-turn">
              <div className="mira-qq" id="mira-sq">Where do I change Papa&apos;s nominee?</div>
              <div className="mira-res" id="mira-sres" aria-live="polite">
                <p><b>Opened Folio health.</b></p>
                <p>In Folio health, tap the folio with no nominee. I will stay beside you.</p>
              </div>
            </div>
            <h5>Or try one of these</h5>
            <div className="mira-bt" id="mira-sch">
              <button type="button">This is my statement, upload it</button>
              <button type="button">Kal Mummy ke liye 10 gram gold liya 1.42 lakh mein</button>
              <button type="button">Remind me 5 days before my SIP date</button>
              <button type="button">Where do I change Papa&apos;s nominee?</button>
              <button type="button">Note: Alpha Flexi Cap is for Aarav&apos;s college</button>
              <button type="button">Sell my gold fund</button>
            </div>
          </div>
          <div className="mira-cmp">
            <form onSubmit={e => e.preventDefault()}>
              <input id="mira-sin" autoComplete="off" aria-label="Tell Mira what to do" placeholder="Tell Mira what to do" />
              <button className="mira-send" type="submit" id="mira-sgo" aria-label="Send">
                <SendArrowIcon />
              </button>
            </form>
          </div>
        </aside>
        <div id="mira-sgd">
          <div className="mira-lit" style={{ left: 250, top: 254, width: 224, height: 42 }} />
          <svg className="mira-ptr" style={{ left: 440, top: 276 }} viewBox="0 0 24 24">
            <path d="M5 3l14 8-6 2-3 6z" />
          </svg>
        </div>
        <button type="button" className="mira-pl mira-again" data-again="">Open it again</button>
      </div>
    </div>
  );
}
