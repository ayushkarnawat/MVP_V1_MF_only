import { useId } from "react";
import { SchemeLogo } from "@/components/SchemeLogo";
import { exploreCopy } from "../exploreCopy";
import type { FundRow, NameGroup, SearchResult, StockGroup } from "../types";
import { FundResultRow } from "./FundResultRow";
import type { SearchGroupsProps as BaseProps } from "./SearchGroups.props";

// BaseProps (the card's contract) is the shared part; the extras are wiring from FundSearchBox.
export interface SearchGroupsProps extends BaseProps {
  activeId?: string;
  optionIdPrefix?: string;
  onHoverOption?: (id: string) => void;
  onSelectStock?: (isin: string) => void;
}

export interface NavigableOption {
  id: string;
  schemeId?: string;
  isin?: string;
  disabled: boolean;
}

// The one place that fixes option order and ids: fund groups first, then stocks, then the inert groups.
// Stock rows open the stock page; fund-house rows stay inert until the backend gives them a route key.
// FundSearchBox navigates this list; SearchGroups renders rows with the same ids.
export function buildOptionList(result: SearchResult | null, prefix: string): NavigableOption[] {
  if (!result) return [];
  const rows: { schemeId?: string; isin?: string; disabled: boolean }[] = [
    ...result.your_funds.map((row) => ({ schemeId: row.scheme_id, disabled: false })),
    ...result.all_funds.map((row) => ({ schemeId: row.scheme_id, disabled: false })),
    ...result.managers.map(() => ({ disabled: true })),
    ...result.stocks.map((row) => ({ isin: row.isin, disabled: false })),
    ...result.fund_houses.map(() => ({ disabled: true })),
  ];
  return rows.map((row, index) => ({ id: `${prefix}-opt-${index}`, ...row }));
}

export function SearchGroups({
  groups,
  onSelectFund,
  activeId,
  optionIdPrefix,
  onHoverOption,
  onSelectStock,
}: SearchGroupsProps) {
  const fallbackId = useId();
  const prefix = optionIdPrefix ?? fallbackId;
  const optionIds = buildOptionList(groups, prefix).map((option) => option.id);
  let optionIndex = 0;
  const nextId = () => optionIds[optionIndex++];

  const renderFundGroup = (
    groupKey: "your_funds" | "all_funds",
    heading: string,
    rows: FundRow[]
  ) => {
    if (rows.length === 0) return null;
    return (
      <div
        key={groupKey}
        data-testid={`ex-search-group-${groupKey}`}
        className="ex-search-group"
        role="group"
        aria-labelledby={`${prefix}-heading-${groupKey}`}
      >
        <div id={`${prefix}-heading-${groupKey}`} className="ex-search-group-heading">{heading}</div>
        {rows.map((row) => {
          const id = nextId();
          return (
            <FundResultRow
              key={row.scheme_id}
              id={id}
              row={row}
              selected={activeId === id}
              onSelect={onSelectFund}
              onMouseMove={() => onHoverOption?.(id)}
            />
          );
        })}
      </div>
    );
  };

  const renderInertGroup = (
    groupKey: "fund_houses" | "managers" | "stocks",
    heading: string,
    rows: (NameGroup | StockGroup)[]
  ) => {
    if (rows.length === 0) return null;
    return (
      <div
        key={groupKey}
        data-testid={`ex-search-group-${groupKey}`}
        className="ex-search-group"
        role="group"
        aria-labelledby={`${prefix}-heading-${groupKey}`}
      >
        <div id={`${prefix}-heading-${groupKey}`} className="ex-search-group-heading">{heading}</div>
        {rows.map((row) => {
          const id = nextId();
          const selected = activeId === id;
          const isin = groupKey === "stocks" ? (row as StockGroup).isin : undefined;
          return (
            <div
              key={`${groupKey}-${row.name}`}
              id={id}
              role="option"
              aria-disabled={isin ? undefined : "true"}
              aria-selected={selected}
              className={`ex-search-row${isin ? "" : " is-inert"}${selected ? " is-selected" : ""}`}
              onClick={isin ? () => onSelectStock?.(isin) : undefined}
              onMouseDown={(event) => event.preventDefault()}
              onMouseMove={() => onHoverOption?.(id)}
            >
              <SchemeLogo
                amcName={groupKey === "fund_houses" ? row.name : undefined}
                schemeName={row.name}
                size="sm"
              />
              <span className="ex-search-row-text">
                <span className="ex-search-row-name">{row.name}</span>
              </span>
            </div>
          );
        })}
      </div>
    );
  };

  return (
    <>
      {renderFundGroup("your_funds", exploreCopy.yourFunds, groups.your_funds)}
      {renderFundGroup("all_funds", exploreCopy.allFunds, groups.all_funds)}
      {renderInertGroup("managers", exploreCopy.fundManagers, groups.managers)}
      {renderInertGroup("stocks", exploreCopy.stocks, groups.stocks)}
      {renderInertGroup("fund_houses", exploreCopy.fundHouses, groups.fund_houses)}
    </>
  );
}
