import { useRef, useState } from "react";
import { AlertTriangle } from "lucide-react";
import { Link } from "react-router";
import { compareDecimalStrings } from "../../../lib/decimal";
import { formatCompactRupees, formatPercent, formatRupees } from "../../../lib/format";
import { usePrintMode } from "../../../lib/printMode";
import type { SynopsisMixItem, SynopsisOut } from "../types";
import { SmallFundsPanel } from "./SmallFundsPanel";
import { synopsisCopy, synopsisText } from "./synopsisCopy";
import { smallLine, sourceLine, staleLine, trimPercent } from "./synopsisLogic";
import { WeightLadder } from "./WeightLadder";
import styles from "./synopsisBand.module.css";

export interface SynopsisBandProps {
  data: SynopsisOut | null;
  status: "loading" | "data" | "error";
  scopeName: string;
  isMemberScope: boolean;
  flagOn: boolean;
  onRetry?: () => void;
  onUpdateMember?: (memberId: string) => void;
}

const MIX_COLOR: Record<SynopsisMixItem["key"], string> = {
  equity: "var(--c1)",
  debt: "var(--c3)",
  gold: "var(--c6)",
  others: "var(--c5)",
};

const MEMBER_COLORS = ["var(--c3)", "var(--c7)", "var(--c5)", "var(--c2)", "var(--c6)"];

function firstName(name: string): string {
  return name.trim().split(/\s+/)[0] ?? "";
}

function joinNames(values: string[]): string {
  if (values.length < 2) return values[0] ?? "";
  return `${values.slice(0, -1).join(", ")} and ${values.at(-1)}`;
}

function SynopsisSkeleton() {
  return (
    <section
      data-testid="mf-01-skeleton"
      role="status"
      aria-label={synopsisCopy.loading}
      className={styles.band}
    >
      <div className={styles.skeletonHead}>
        <div className={`sk ${styles.skBlock}`} style={{ width: "160px", height: "14px" }} />
      </div>
      <div className={styles.topRow}>
        <div className={styles.zone}>
          <div className={`sk ${styles.skBlock}`} style={{ width: "30%", height: "10px" }} />
          <div className={`sk ${styles.skBlock}`} style={{ width: "100%", height: "34px", marginTop: "12px" }} />
          <div className={`sk ${styles.skBlock}`} style={{ width: "80%", height: "12px", marginTop: "12px" }} />
        </div>
        <div className={`${styles.zone} ${styles.zoneBorderLeft}`}>
          <div className={`sk ${styles.skBlock}`} style={{ width: "30%", height: "10px" }} />
          <div className={`sk ${styles.skBlock}`} style={{ width: "100%", height: "12px", marginTop: "12px" }} />
          <div className={`sk ${styles.skBlock}`} style={{ width: "80%", height: "30px", marginTop: "12px" }} />
        </div>
        <div className={`${styles.zone} ${styles.zoneBorderLeft}`}>
          <div className={`sk ${styles.skBlock}`} style={{ width: "30%", height: "10px" }} />
          <div className={`sk ${styles.skBlock}`} style={{ width: "100%", height: "12px", marginTop: "12px" }} />
          <div className={`sk ${styles.skBlock}`} style={{ width: "80%", height: "30px", marginTop: "12px" }} />
        </div>
      </div>
      <div className={styles.bottomRow}>
        <div className={styles.zone}>
          <div className={`sk ${styles.skBlock}`} style={{ width: "30%", height: "10px" }} />
          <div className={`sk ${styles.skBlock}`} style={{ width: "100%", height: "60px", marginTop: "12px" }} />
          <div className={`sk ${styles.skBlock}`} style={{ width: "80%", height: "12px", marginTop: "12px" }} />
        </div>
        <div className={`${styles.zone} ${styles.zoneBorderLeft}`}>
          <div className={`sk ${styles.skBlock}`} style={{ width: "30%", height: "10px" }} />
          <div className={`sk ${styles.skBlock}`} style={{ width: "100%", height: "40px", marginTop: "12px" }} />
          <div className={`sk ${styles.skBlock}`} style={{ width: "80%", height: "24px", marginTop: "12px" }} />
        </div>
      </div>
    </section>
  );
}

export function SynopsisBand({
  data,
  status,
  scopeName,
  isMemberScope,
  onUpdateMember,
}: SynopsisBandProps) {
  const printMode = usePrintMode();
  const [panelOpen, setPanelOpen] = useState(false);
  const moreButtonRef = useRef<HTMLButtonElement>(null);

  if (status === "loading") {
    return <SynopsisSkeleton />;
  }

  if (status === "error" || !data) {
    return null;
  }

  const directPct = data.plan_split ? trimPercent(data.plan_split.direct.pct).slice(0, -1) : "0";
  const hasSips = data.sips.active_count > 0 && compareDecimalStrings(data.sips.monthly_total, "0") > 0;
  const spreadLineText = hasSips
    ? synopsisText(synopsisCopy.directSips, {
        n: directPct,
        amount: formatRupees(data.sips.monthly_total).replace(/^₹/, ""),
      })
    : synopsisText(synopsisCopy.directNoSips, { n: directPct });

  const selectedMember = data.member_shares.find(member => member.selected);
  const membersCaption = isMemberScope && selectedMember
    ? synopsisText(synopsisCopy.memberShare, {
        First: firstName(selectedMember.name),
        n: trimPercent(selectedMember.pct).slice(0, -1),
      })
    : synopsisCopy.membersMeaning;

  const small = smallLine(data.small_holdings, scopeName);
  const stale = staleLine(data.stale);
  const isOnlyFund = Boolean(data.largest_fund?.is_only_fund);

  return (
    <section
      id="overview-at-a-glance"
      data-testid="mf-01-band"
      aria-label={synopsisCopy.title}
      className={styles.band}
    >
      <div className={styles.header}>
        <div className={styles.headerLeft}>
          <h3 className={styles.title}>{synopsisCopy.title}</h3>
          <span data-testid="mf-01-new-chip" className={styles.newPill}>
            {synopsisCopy.newChip}
          </span>
          <span className={styles.scopeName}>{scopeName}</span>
        </div>
        <span data-testid="mf-01-source" className={styles.source}>
          {sourceLine(data.sources, isMemberScope)}
        </span>
      </div>

      <div className={styles.topRow}>
        <div data-testid="mf-01-spread" className={styles.zone}>
          <div className={styles.zoneHead}>
            <span className={styles.eyebrow}>{synopsisCopy.spread}</span>
          </div>
          <div className={styles.spreadGrid}>
            <div data-testid="mf-01-spread-funds" className={styles.spreadCell}>
              <div className={styles.spreadNumRow}>
                <span className={styles.spreadNum}>{data.unique_funds.value}</span>
                <span className={styles.spreadUnit}>
                  {data.unique_funds.value === 1 ? synopsisCopy.fund : synopsisCopy.funds}
                </span>
              </div>
              <div className={styles.meaning}>
                {data.unique_funds.value === 1 ? synopsisCopy.heldInOneFolio : synopsisCopy.countedOnce}
              </div>
            </div>

            <div data-testid="mf-01-spread-folios" className={styles.spreadCell}>
              <div className={styles.spreadNumRow}>
                <span className={styles.spreadNum}>{data.folio_count.value}</span>
                <span className={styles.spreadUnit}>
                  {data.folio_count.value === 1 ? synopsisCopy.folio : synopsisCopy.folios}
                </span>
                <span data-testid="mf-01-new-chip" className={styles.newPillSmall}>
                  {synopsisCopy.newChip}
                </span>
              </div>
              <div className={styles.meaning}>{synopsisCopy.foliosMeaning}</div>
            </div>

            <div data-testid="mf-01-spread-houses" className={styles.spreadCell}>
              <div className={styles.spreadNumRow}>
                <span className={styles.spreadNum}>{data.fund_house_count.value}</span>
                <span className={styles.spreadUnit}>
                  {data.fund_house_count.value === 1 ? synopsisCopy.fundHouse : synopsisCopy.fundHouses}
                </span>
              </div>
              <div className={styles.meaning}>{synopsisCopy.housesMeaning}</div>
            </div>
          </div>
          <div data-testid="mf-01-spread-line" className={styles.spreadLine}>
            {spreadLineText}
          </div>
        </div>

        <div data-testid="mf-01-mix" className={`${styles.zone} ${styles.zoneBorderLeft}`}>
          <div className={styles.zoneHead}>
            <span className={styles.eyebrow}>{synopsisCopy.mix}</span>
            {!printMode && (
              <Link
                to="/portfolio/mutual-funds/allocation"
                data-clickable=""
                data-effect="navigate"
                data-testid="mf-01-mix-link"
                className={styles.link}
              >
                {synopsisCopy.allocation}
              </Link>
            )}
          </div>
          <div data-testid="mf-01-mix-bar" className={styles.stackedBar}>
            {data.asset_mix.items.map(item => (
              <i
                key={item.key}
                style={{ width: `${item.pct}%`, background: MIX_COLOR[item.key] }}
              />
            ))}
          </div>
          <div className={styles.mixGrid}>
            {data.asset_mix.items.map(item => (
              <div key={item.key} data-testid="mf-01-mix-row" className={styles.legendRow}>
                <span className={styles.dot} style={{ background: MIX_COLOR[item.key] }} />
                <span className={styles.bodyText}>{synopsisCopy[item.key]}</span>
                <b className={styles.numRight}>{trimPercent(item.pct)}</b>
              </div>
            ))}
          </div>
          <div className={styles.caption}>{synopsisCopy.mixMeaning}</div>
        </div>

        <div data-testid="mf-01-members" className={`${styles.zone} ${styles.zoneBorderLeft}`}>
          <div className={styles.zoneHead}>
            <span className={styles.eyebrow}>
              {isMemberScope ? synopsisCopy.familyShare : synopsisCopy.members}
            </span>
          </div>
          <div className={styles.stackedBar}>
            {data.member_shares.map((member, index) => {
              const dimmed = isMemberScope && !member.selected;
              return (
                <i
                  key={member.member_id}
                  style={{
                    width: `${member.pct}%`,
                    background: MEMBER_COLORS[index % MEMBER_COLORS.length],
                    opacity: dimmed ? 0.25 : 1,
                  }}
                />
              );
            })}
          </div>
          <div className={styles.membersList}>
            {data.member_shares.map((member, index) => {
              const dimmed = isMemberScope && !member.selected;
              return (
                <div
                  key={member.member_id}
                  data-testid="mf-01-members-row"
                  className={styles.memberRow}
                  style={{ opacity: dimmed ? 0.55 : 1 }}
                >
                  <span
                    className={styles.dot}
                    style={{ background: MEMBER_COLORS[index % MEMBER_COLORS.length] }}
                  />
                  <span className={isMemberScope && member.selected ? styles.selectedName : styles.bodyText}>
                    {member.name}
                  </span>
                  <b className={styles.numRight}>{trimPercent(member.pct)}</b>
                </div>
              );
            })}
          </div>
          <div className={styles.caption}>{membersCaption}</div>
        </div>
      </div>

      <div className={styles.bottomRow}>
        <div data-testid="mf-01-big" className={styles.zone}>
          <div className={styles.zoneHead}>
            <span className={styles.eyebrow}>{synopsisCopy.big}</span>
          </div>

          {isOnlyFund && data.largest_fund ? (
            <div className={styles.singleFundGrid}>
              <div>
                <div className={styles.subLabel}>{synopsisCopy.onlyFund}</div>
                <div data-testid="mf-01-largest-name" className={styles.largestName}>
                  {data.largest_fund.fund_name}
                </div>
                <div className={styles.largestPctRow}>
                  <span data-testid="mf-01-largest-pct" className={styles.largestPct}>
                    {formatPercent(data.largest_fund.pct)}
                  </span>
                  <span className={styles.largestSuffix}>
                    {isMemberScope
                      ? synopsisText(synopsisCopy.ofMemberPortfolio, { First: firstName(scopeName) })
                      : synopsisCopy.ofPortfolio}
                  </span>
                </div>
                <div className={styles.largestDetail}>
                  {synopsisText(synopsisCopy.onlyFundValue, {
                    amount: formatCompactRupees(data.largest_fund.value),
                    First: firstName(scopeName),
                  })}
                </div>
              </div>
              <div>
                <p className={styles.liquidNote}>
                  {synopsisText(synopsisCopy.liquidFund, {
                    House: data.top_amcs[0]?.name ?? "",
                  })}
                </p>
              </div>
            </div>
          ) : (
            <div className={styles.bigGrid}>
              {data.largest_fund && (
                <div>
                  <div className={styles.subLabel}>{synopsisCopy.largestFund}</div>
                  <div data-testid="mf-01-largest-name" className={styles.largestName}>
                    {data.largest_fund.fund_name}
                  </div>
                  <div className={styles.largestPctRow}>
                    <span data-testid="mf-01-largest-pct" className={styles.largestPct}>
                      {formatPercent(data.largest_fund.pct)}
                    </span>
                    <span className={styles.largestSuffix}>
                      {isMemberScope
                        ? synopsisText(synopsisCopy.ofMemberPortfolio, { First: firstName(scopeName) })
                        : synopsisCopy.ofPortfolio}
                    </span>
                  </div>
                  <div className={styles.largestDetail}>
                    {data.largest_fund.folio_count === 1
                      ? synopsisText(synopsisCopy.largestDetailOneFolio, {
                          amount: formatCompactRupees(data.largest_fund.value),
                        })
                      : synopsisText(synopsisCopy.largestDetail, {
                          amount: formatCompactRupees(data.largest_fund.value),
                          Names: joinNames(data.largest_fund.member_names),
                          n: data.largest_fund.folio_count,
                        })}
                  </div>
                </div>
              )}

              <div data-testid="mf-01-houses">
                <div className={styles.subHead}>
                  <span className={styles.subLabel}>{synopsisCopy.topHouses}</span>
                  {!printMode && (
                    <button
                      type="button"
                      data-clickable=""
                      data-effect="navigate"
                      data-testid="mf-01-houses-all"
                      className={styles.linkBtn}
                      onClick={() => {
                        document.getElementById("overview-amc-allocation")?.scrollIntoView({ behavior: "smooth" });
                      }}
                    >
                      {synopsisText(synopsisCopy.allHouses, { n: data.fund_house_count.value })}
                    </button>
                  )}
                </div>
                <div className={styles.rankList}>
                  {data.top_amcs.map((amc, index) => (
                    <div key={amc.name} data-testid="mf-01-house-row">
                      <div className={styles.rankRowHead}>
                        <span className={styles.rankNameWrap}>
                          <span className={styles.rankNum}>{index + 1}</span>
                          {amc.name}
                        </span>
                        <b className={styles.numRight}>{trimPercent(amc.pct)}</b>
                      </div>
                      <div className={styles.rankTrack}>
                        <i className={styles.rankFillHouse} style={{ width: `${amc.bar_pct}%` }} />
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {data.top_stocks !== null && (
                <div data-testid="mf-01-stocks">
                  <div className={styles.subHead}>
                    <span className={styles.subLabel}>{synopsisCopy.topStocks}</span>
                    {!printMode && (
                      <Link
                        to="/portfolio/mutual-funds/holdings"
                        data-clickable=""
                        data-effect="navigate"
                        data-testid="mf-01-holdings-link"
                        className={styles.link}
                      >
                        {synopsisCopy.holdings}
                      </Link>
                    )}
                  </div>
                  <div className={styles.rankList}>
                    {data.top_stocks.items.map((stock, index) => (
                      <div key={stock.name} data-testid="mf-01-stock-row">
                        <div className={styles.rankRowHead}>
                          <span className={styles.rankNameWrap}>
                            <span className={styles.rankNum}>{index + 1}</span>
                            {stock.name}
                          </span>
                          <b className={styles.numRight}>{formatPercent(stock.pct)}</b>
                        </div>
                        <div className={styles.rankTrack}>
                          <i className={styles.rankFillStock} style={{ width: `${stock.bar_pct}%` }} />
                        </div>
                      </div>
                    ))}
                  </div>
                  {data.top_stocks.coverage_low ? (
                    <div data-testid="mf-01-coverage" className={styles.coverageWarn}>
                      <AlertTriangle size={12} aria-hidden="true" className={styles.coverageWarnIcon} />
                      <span>
                        {synopsisText(synopsisCopy.lowCoverage, {
                          n: trimPercent(data.top_stocks.coverage_pct).slice(0, -1),
                          k: data.top_stocks.unpublished_fund_count,
                        })}
                      </span>
                    </div>
                  ) : (
                    <div data-testid="mf-01-coverage" className={styles.coverageOk}>
                      {synopsisText(synopsisCopy.coverage, {
                        n: trimPercent(data.top_stocks.coverage_pct).slice(0, -1),
                      })}
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </div>

        <div data-testid="mf-01-small" className={`${styles.zone} ${styles.zoneBorderLeft}`}>
          <div className={styles.zoneHead}>
            <span className={styles.eyebrow}>{synopsisCopy.small}</span>
          </div>

          <WeightLadder
            weights={data.small_holdings.weights.map(weight => weight.pct)}
            linePct={data.small_holdings.line_pct}
          />

          {small.kind === "one" && (
            <div data-testid="mf-01-small-none" className={styles.smallSummary}>
              {small.heading}
            </div>
          )}

          {small.kind === "none" && (
            <div data-testid="mf-01-small-none" className={styles.smallSummary}>
              <div>{small.heading}</div>
              {small.detail && <div className={styles.mutedSmall}>{small.detail}</div>}
            </div>
          )}

          {small.kind === "some" && (
            <>
              <div className={styles.smallSummary}>
                <b data-testid="mf-01-small-count">{small.heading}</b>{" "}
                <span className={styles.muted}>{small.detail}</span>
              </div>

              <div className={styles.smallList}>
                {small.items.map((item, index) => (
                  <div
                    key={`${item.scheme_id}-${index}`}
                    data-testid="mf-01-small-item"
                    className={styles.smallRow}
                  >
                    <span className={styles.smallName}>
                      {item.fund_name}{" "}
                      <span className={styles.mutedXs}>
                        {synopsisText(synopsisCopy.smallMember, {
                          First: firstName(item.member_names[0] ?? ""),
                        })}
                      </span>
                    </span>
                    <span className={styles.smallRight}>
                      <span className={styles.muted}>{formatRupees(item.value)}</span>{" "}
                      <b>{formatPercent(item.pct)}</b>
                    </span>
                  </div>
                ))}
              </div>

              <div className={styles.smallFooter}>
                <span className={styles.muted}>{synopsisCopy.informationOnly}</span>
                {!printMode && small.more > 0 && (
                  <button
                    ref={moreButtonRef}
                    type="button"
                    data-clickable=""
                    data-effect="open"
                    data-testid="mf-01-small-more"
                    className={styles.linkBtn}
                    onClick={() => setPanelOpen(open => !open)}
                  >
                    {synopsisText(synopsisCopy.more, { k: small.more })}
                  </button>
                )}
              </div>

              {panelOpen && (
                <SmallFundsPanel
                  items={data.small_holdings.items}
                  total={data.small_holdings.total_value}
                  fundCount={data.unique_funds.value}
                  linePct={data.small_holdings.line_pct}
                  onClose={() => {
                    setPanelOpen(false);
                    moreButtonRef.current?.focus();
                  }}
                  onShow={() => {
                    document.getElementById("overview-mutual-funds")?.scrollIntoView({ behavior: "smooth" });
                  }}
                />
              )}
            </>
          )}
        </div>
      </div>

      {stale && (
        <div data-testid="mf-01-stale" className={styles.staleBar}>
          <AlertTriangle size={15} aria-hidden="true" className={styles.staleIcon} />
          <span>
            <b>{stale.heading}</b> {stale.detail}
          </span>
          {!printMode && (
            <div className={styles.staleActions}>
              {stale.actions.map(action => (
                <button
                  key={action.memberId}
                  type="button"
                  data-clickable=""
                  data-effect="open"
                  data-testid="mf-01-stale-action"
                  className={styles.linkBtn}
                  onClick={() => onUpdateMember?.(action.memberId)}
                >
                  {action.label}
                </button>
              ))}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
