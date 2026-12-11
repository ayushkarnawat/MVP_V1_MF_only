import { useId, useState } from "react";
import { formatDate, formatRupees } from "../../lib/format";
import { goldAddCopy } from "./goldAddCopy";
import type { SeriesRow } from "./goldAdd.types";

type HowBought = "at_issue" | "applied_online" | "later_exchange";

export interface SgbStepValue {
  grams?: string;
  series?: SeriesRow;
  sgb_series_id?: string;
  bought_online_discount?: boolean;
  purchase_price?: string;
  purchase_date?: string;
  [key: string]: unknown;
}

export interface SgbStepProps {
  value: SgbStepValue;
  onSearch: (query: string) => Promise<{ series: SeriesRow[] }>;
  onChange: (next: SgbStepValue) => void;
}

export function SgbStep({ value, onSearch, onChange }: SgbStepProps) {
  const baseId = useId();
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SeriesRow[]>([]);
  const [pickedSeries, setPickedSeries] = useState<SeriesRow | undefined>(value.series);

  const [investmentName, setInvestmentName] = useState(value.series?.name ?? "");
  const [issueDate, setIssueDate] = useState(value.series?.issue_date ?? "");
  const [issuePrice, setIssuePrice] = useState(value.series?.issue_price ?? "");
  const [ratePct, setRatePct] = useState(value.series?.rate_pct ?? "");
  const [maturityDate, setMaturityDate] = useState(value.series?.maturity_date ?? "");
  const [earlyFrom, setEarlyFrom] = useState(value.series?.first_premature_date ?? "");
  const [grams, setGrams] = useState(value.grams ?? "");
  const [howBought, setHowBought] = useState<HowBought>("at_issue");
  const [purchaseDate, setPurchaseDate] = useState(value.purchase_date ?? value.series?.issue_date ?? "");
  const [purchasePrice, setPurchasePrice] = useState(value.purchase_price ?? value.series?.issue_price ?? "");

  const handleSearchChange = (nextQuery: string) => {
    setQuery(nextQuery);
    void onSearch(nextQuery)
      .then((res) => {
        setResults(res?.series ?? []);
      })
      .catch(() => {
        setResults([]);
      });
  };

  const handlePickSeries = (series: SeriesRow) => {
    setPickedSeries(series);
    setResults([]);
    setInvestmentName(series.name);
    setIssueDate(series.issue_date);
    setIssuePrice(series.issue_price);
    setRatePct(series.rate_pct);
    setMaturityDate(series.maturity_date);
    setEarlyFrom(series.first_premature_date);
    setHowBought("at_issue");
    setPurchaseDate(series.issue_date);
    setPurchasePrice(series.issue_price);
    onChange({
      ...value,
      sgb_series_id: series.id,
      series,
      grams,
      bought_online_discount: false,
      purchase_date: series.issue_date,
      purchase_price: series.issue_price,
    });
  };

  const handleHowBought = (mode: HowBought) => {
    setHowBought(mode);
    if (mode === "applied_online" && pickedSeries?.online_price != null) {
      setPurchasePrice(pickedSeries.online_price);
      setPurchaseDate(issueDate);
      onChange({
        ...value,
        sgb_series_id: pickedSeries.id,
        grams,
        bought_online_discount: true,
        purchase_price: pickedSeries.online_price,
        purchase_date: issueDate,
      });
    } else if (mode === "at_issue") {
      setPurchasePrice(issuePrice);
      setPurchaseDate(issueDate);
      onChange({
        ...value,
        sgb_series_id: pickedSeries?.id,
        grams,
        bought_online_discount: false,
        purchase_price: issuePrice,
        purchase_date: issueDate,
      });
    } else {
      onChange({
        ...value,
        sgb_series_id: pickedSeries?.id,
        grams,
        bought_online_discount: false,
        purchase_price: purchasePrice,
        purchase_date: purchaseDate,
      });
    }
  };

  const searchId = `${baseId}-search`;
  const searchHintId = `${baseId}-search-hint`;
  const gramsId = `${baseId}-grams`;
  const gramsHintId = `${baseId}-grams-hint`;
  const nameId = `${baseId}-name`;
  const issueDateId = `${baseId}-issue-date`;
  const issuePriceId = `${baseId}-issue-price`;
  const rateId = `${baseId}-rate`;
  const maturityId = `${baseId}-maturity`;
  const earlyId = `${baseId}-early`;
  const purchaseDateId = `${baseId}-purchase-date`;
  const purchasePriceId = `${baseId}-purchase-price`;

  const autoBadge = (
    <span
      aria-hidden="true"
      className="rounded-full bg-[var(--pos-bg)] px-[var(--space-2)] py-[var(--space-1)] text-[length:var(--type-caption-size)] font-bold text-[var(--pos-text)]"
    >
      {goldAddCopy.auto}
    </span>
  );

  return (
    <section className="space-y-[var(--space-4)]">
      <div className="flex flex-col gap-[var(--space-1)]">
        <label
          htmlFor={searchId}
          className="text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text)]"
        >
          {goldAddCopy.sgb.which}
        </label>
        <input
          id={searchId}
          type="search"
          value={query}
          aria-required="true"
          aria-describedby={searchHintId}
          onChange={(e) => handleSearchChange(e.target.value)}
          className="rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-[var(--space-3)] py-[var(--space-2)] text-[length:var(--type-body-size)] text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
        />
        <p
          id={searchHintId}
          className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]"
        >
          {goldAddCopy.sgb.searchHint}
        </p>
      </div>

      {results.length > 0 && (
        <ul className="overflow-hidden rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)]">
          {results.map((series) => (
            <li key={series.id} className="border-b border-[var(--ui-divider)] last:border-b-0">
              <button
                type="button"
                onClick={() => handlePickSeries(series)}
                className="flex w-full flex-col items-start px-[var(--space-3)] py-[var(--space-2)] text-left transition-colors duration-[var(--motion-fast)] hover:bg-[var(--ui-row-hover)] motion-reduce:transition-none focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
              >
                <span className="text-[length:var(--type-body-size)] font-bold text-[var(--ui-text)]">
                  {series.name}
                </span>
                <span className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
                  {`${goldAddCopy.sgb.issued} ${formatDate(series.issue_date)} · ${formatRupees(series.issue_price)} ${goldAddCopy.sgb.perGram}`}
                  {series.online_price !== null
                    ? ` (${formatRupees(series.online_price)} ${goldAddCopy.sgb.online})`
                    : ""}
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}

      {pickedSeries && (
        <div className="grid grid-cols-1 gap-[var(--space-4)] sm:grid-cols-2">
          <div className="flex flex-col gap-[var(--space-1)]">
            <div className="flex items-center justify-between gap-[var(--space-2)]">
              <label
                htmlFor={nameId}
                className="text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text)]"
              >
                {goldAddCopy.sgb.name}
              </label>
              {autoBadge}
            </div>
            <input
              id={nameId}
              type="text"
              value={investmentName}
              onChange={(e) => {
                setInvestmentName(e.target.value);
                onChange({ ...value, investment_name: e.target.value });
              }}
              className="rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--pos-bg)] px-[var(--space-3)] py-[var(--space-2)] text-[length:var(--type-body-size)] text-[var(--pos-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
            />
          </div>

          <div className="flex flex-col gap-[var(--space-1)]">
            <div className="flex items-center justify-between gap-[var(--space-2)]">
              <label
                htmlFor={issueDateId}
                className="text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text)]"
              >
                {goldAddCopy.sgb.issueDate}
              </label>
              {autoBadge}
            </div>
            <input
              id={issueDateId}
              type="date"
              value={issueDate}
              onChange={(e) => {
                setIssueDate(e.target.value);
                onChange({ ...value, issue_date: e.target.value });
              }}
              className="rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--pos-bg)] px-[var(--space-3)] py-[var(--space-2)] text-[length:var(--type-body-size)] text-[var(--pos-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
            />
          </div>

          <div className="flex flex-col gap-[var(--space-1)]">
            <div className="flex items-center justify-between gap-[var(--space-2)]">
              <label
                htmlFor={issuePriceId}
                className="text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text)]"
              >
                {goldAddCopy.sgb.issuePrice}
              </label>
              {autoBadge}
            </div>
            <div className="flex items-center gap-[var(--space-2)] rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--pos-bg)] px-[var(--space-3)] py-[var(--space-2)]">
              <span aria-hidden="true" className="text-[length:var(--type-body-size)] text-[var(--pos-text)]">
                ₹
              </span>
              <input
                id={issuePriceId}
                type="text"
                inputMode="decimal"
                value={issuePrice}
                onChange={(e) => {
                  setIssuePrice(e.target.value);
                  onChange({ ...value, issue_price: e.target.value });
                }}
                className="w-full bg-transparent text-[length:var(--type-body-size)] text-[var(--pos-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
              />
              <span aria-hidden="true" className="whitespace-nowrap text-[length:var(--type-caption-size)] text-[var(--pos-text)]">
                {goldAddCopy.sgb.perGram}
              </span>
            </div>
          </div>

          <div className="flex flex-col gap-[var(--space-1)]">
            <div className="flex items-center justify-between gap-[var(--space-2)]">
              <label
                htmlFor={rateId}
                className="text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text)]"
              >
                {goldAddCopy.sgb.rate}
              </label>
              {autoBadge}
            </div>
            <div className="flex items-center gap-[var(--space-2)] rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--pos-bg)] px-[var(--space-3)] py-[var(--space-2)]">
              <input
                id={rateId}
                type="text"
                inputMode="decimal"
                value={ratePct}
                onChange={(e) => {
                  setRatePct(e.target.value);
                  onChange({ ...value, rate_pct: e.target.value });
                }}
                className="w-full bg-transparent text-[length:var(--type-body-size)] text-[var(--pos-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
              />
              <span aria-hidden="true" className="whitespace-nowrap text-[length:var(--type-caption-size)] text-[var(--pos-text)]">
                {goldAddCopy.sgb.rateSuffix}
              </span>
            </div>
          </div>

          <div className="flex flex-col gap-[var(--space-1)]">
            <div className="flex items-center justify-between gap-[var(--space-2)]">
              <label
                htmlFor={maturityId}
                className="text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text)]"
              >
                {goldAddCopy.sgb.maturity}
              </label>
              {autoBadge}
            </div>
            <input
              id={maturityId}
              type="date"
              value={maturityDate}
              onChange={(e) => {
                setMaturityDate(e.target.value);
                onChange({ ...value, maturity_date: e.target.value });
              }}
              className="rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--pos-bg)] px-[var(--space-3)] py-[var(--space-2)] text-[length:var(--type-body-size)] text-[var(--pos-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
            />
          </div>

          <div className="flex flex-col gap-[var(--space-1)]">
            <div className="flex items-center justify-between gap-[var(--space-2)]">
              <label
                htmlFor={earlyId}
                className="text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text)]"
              >
                {goldAddCopy.sgb.earlyFrom}
              </label>
              {autoBadge}
            </div>
            <input
              id={earlyId}
              type="date"
              value={earlyFrom}
              onChange={(e) => {
                setEarlyFrom(e.target.value);
                onChange({ ...value, first_premature_date: e.target.value });
              }}
              className="rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--pos-bg)] px-[var(--space-3)] py-[var(--space-2)] text-[length:var(--type-body-size)] text-[var(--pos-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
            />
          </div>
        </div>
      )}

      <div className={pickedSeries ? "grid grid-cols-1 gap-[var(--space-4)] sm:grid-cols-2" : undefined}>
        <div className="flex flex-col gap-[var(--space-1)]">
          <label
            htmlFor={gramsId}
            className="text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text)]"
          >
            {goldAddCopy.sgb.grams}
          </label>
          <input
            id={gramsId}
            type="text"
            inputMode="decimal"
            value={grams}
            aria-required="true"
            aria-describedby={gramsHintId}
            onChange={(e) => {
              setGrams(e.target.value);
              onChange({ ...value, grams: e.target.value });
            }}
            className="rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-[var(--space-3)] py-[var(--space-2)] text-[length:var(--type-body-size)] text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
          />
          <p
            id={gramsHintId}
            className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]"
          >
            {goldAddCopy.sgb.gramsHint}
          </p>
        </div>

        {pickedSeries && (
          <div className="flex flex-col gap-[var(--space-2)]">
            <span className="text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text)]">
              {goldAddCopy.sgb.howBought}
            </span>
            <div className="flex flex-wrap gap-[var(--space-2)]">
              <button
                type="button"
                aria-pressed={howBought === "at_issue"}
                onClick={() => handleHowBought("at_issue")}
                className={`rounded-full px-[var(--space-3)] py-[var(--space-1)] text-[length:var(--type-caption-size)] font-semibold transition-colors duration-[var(--motion-fast)] motion-reduce:transition-none focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)] ${
                  howBought === "at_issue"
                    ? "bg-[var(--ui-text)] text-[var(--ui-page)]"
                    : "border border-[var(--ui-border)] bg-[var(--ui-elevated)] text-[var(--ui-text)]"
                }`}
              >
                {goldAddCopy.sgb.atIssue}
              </button>
              {pickedSeries.online_price !== null && (
                <button
                  type="button"
                  aria-pressed={howBought === "applied_online"}
                  onClick={() => handleHowBought("applied_online")}
                  className={`rounded-full px-[var(--space-3)] py-[var(--space-1)] text-[length:var(--type-caption-size)] font-semibold transition-colors duration-[var(--motion-fast)] motion-reduce:transition-none focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)] ${
                    howBought === "applied_online"
                      ? "bg-[var(--ui-text)] text-[var(--ui-page)]"
                      : "border border-[var(--ui-border)] bg-[var(--ui-elevated)] text-[var(--ui-text)]"
                  }`}
                >
                  {goldAddCopy.sgb.appliedOnline}
                </button>
              )}
              <button
                type="button"
                aria-pressed={howBought === "later_exchange"}
                onClick={() => handleHowBought("later_exchange")}
                className={`rounded-full px-[var(--space-3)] py-[var(--space-1)] text-[length:var(--type-caption-size)] font-semibold transition-colors duration-[var(--motion-fast)] motion-reduce:transition-none focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)] ${
                  howBought === "later_exchange"
                    ? "bg-[var(--ui-text)] text-[var(--ui-page)]"
                    : "border border-[var(--ui-border)] bg-[var(--ui-elevated)] text-[var(--ui-text)]"
                }`}
              >
                {goldAddCopy.sgb.laterExchange}
              </button>
            </div>
          </div>
        )}
      </div>

      {pickedSeries && (
        <div className="space-y-[var(--space-3)]">

          <div className="grid grid-cols-1 gap-[var(--space-4)] sm:grid-cols-2">
            <div className="flex flex-col gap-[var(--space-1)]">
              <div className="flex items-center justify-between gap-[var(--space-2)]">
                <label
                  htmlFor={purchaseDateId}
                  className="text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text)]"
                >
                  {goldAddCopy.sgb.purchaseDate}
                </label>
                {howBought !== "later_exchange" && autoBadge}
              </div>
              <input
                id={purchaseDateId}
                type="date"
                value={purchaseDate}
                onChange={(e) => {
                  setPurchaseDate(e.target.value);
                  onChange({ ...value, purchase_date: e.target.value });
                }}
                className={`rounded-[var(--radius-md)] border border-[var(--ui-border)] px-[var(--space-3)] py-[var(--space-2)] text-[length:var(--type-body-size)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)] ${
                  howBought !== "later_exchange"
                    ? "bg-[var(--pos-bg)] text-[var(--pos-text)]"
                    : "bg-[var(--ui-elevated)] text-[var(--ui-text)]"
                }`}
              />
            </div>

            <div className="flex flex-col gap-[var(--space-1)]">
              <div className="flex items-center justify-between gap-[var(--space-2)]">
                <label
                  htmlFor={purchasePriceId}
                  className="text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text)]"
                >
                  {goldAddCopy.sgb.purchasePrice}
                </label>
                {howBought !== "later_exchange" && autoBadge}
              </div>
              <div
                className={`flex items-center gap-[var(--space-2)] rounded-[var(--radius-md)] border border-[var(--ui-border)] px-[var(--space-3)] py-[var(--space-2)] ${
                  howBought !== "later_exchange"
                    ? "bg-[var(--pos-bg)] text-[var(--pos-text)]"
                    : "bg-[var(--ui-elevated)] text-[var(--ui-text)]"
                }`}
              >
                <span aria-hidden="true" className="text-[length:var(--type-body-size)]">
                  ₹
                </span>
                <input
                  id={purchasePriceId}
                  type="text"
                  inputMode="decimal"
                  value={purchasePrice}
                  onChange={(e) => {
                    setPurchasePrice(e.target.value);
                    onChange({ ...value, purchase_price: e.target.value });
                  }}
                  className="w-full bg-transparent text-[length:var(--type-body-size)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
                />
                <span aria-hidden="true" className="whitespace-nowrap text-[length:var(--type-caption-size)]">
                  {goldAddCopy.sgb.perGram}
                </span>
              </div>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
