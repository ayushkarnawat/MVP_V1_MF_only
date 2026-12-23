import { useState } from "react";
import { DataTable } from "../../ui/DataTable";
import { KpiTiles } from "../../ui/KpiTiles";
import { Segmented } from "../../ui/Segmented";
import "../system/systemPage.css";

// invented numbers, for the plan's picture only
const ROWS: [string, string, string, string, string, string][] = [
  ["PDF reports", "Full report", "1 min 52 s", "3 min 31 s", "6 of 9", "1 min 48 s"],
  ["Statement upload", "Reading the statement", "14.2 s", "41.0 s", "3 of 12", "13.6 s"],
  ["After an import", "Analytics rebuild", "11.8 s", "26.4 s", "0 of 12", "12.1 s"],
  ["Mutual Funds", "Distributor comparison", "2.4 s", "6.9 s", "8 of 41", "2.2 s"],
  ["Mutual Funds", "Holdings", "0.9 s", "4.1 s", "5 of 388", "3.8 s"],
  ["Gold", "Dashboard", "0.8 s", "3.4 s", "2 of 64", "0.8 s"],
  ["Explore", "Compare", "0.7 s", "3.2 s", "1 of 57", "0.6 s"],
];
export function PageSpeedPage() {
  const [week, setWeek] = useState("this");
  const slow = (v: string, r: string[]) => <span style={{ color: r[4].startsWith("0 ") ? undefined : "var(--neg-text)", fontWeight: 600 }}>{v}</span>;
  return (
    <div className="ufa-sys-page">
      <div className="ufa-sys-ph">
        <div>
          <h1 className="ufa-sys-h1">Page speed</h1>
          <div className="ufa-sys-sub">How long each part of the app took on our server, slowest first.</div>
        </div>
        <Segmented value={week} onChange={setWeek} ariaLabel="Week" items={[{ value: "this", label: "This week" }, { value: "last", label: "Last week" }, { value: "4", label: "Last 4 weeks" }]} />
      </div>
      <KpiTiles columns={3} tiles={[
        { key: "a", label: "Slow parts", value: "6 of 74", tone: "warn", note: "21 to 27 Dec 2026" },
        { key: "b", label: "Slowest part", value: "Full report", tone: "neg", note: "1 min 52 s on average" },
        { key: "c", label: "Slow requests", value: "25 of 9,412", tone: "neutral", note: "0.3% of all requests" },
      ]} />
      <div style={{ height: 16 }} />
      <DataTable heads={["Page", "Part", "Average", "Slowest", "Slow", "Average, week before"]} rows={ROWS.map(r => [r[0], r[1], r[2], slow(r[3], r), r[4], r[5]])} />
      <p className="ufa-kpi-note" style={{ marginTop: 12 }}>Slow means: a page part over 2 s, a statement over 20 s, an analytics rebuild over 30 s, a PDF over 1 min.</p>
    </div>
  );
}
