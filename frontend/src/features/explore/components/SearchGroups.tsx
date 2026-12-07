import { useId } from "react";
import { SchemeLogo } from "@/components/SchemeLogo";
import { exploreCopy } from "../exploreCopy";
import type { FundRow, NameGroup, SearchResult, StockGroup } from "../types";
import { FundResultRow } from "./FundResultRow";

export interface SearchGroupsProps {
  groups: SearchResult;
  onSelectFund: (id: string) => void;
  activeId?: string;
  optionIdPrefix?: string;
  onHoverOption?: (id: string) => void;
}

export function SearchGroups({
  groups,
  onSelectFund,
  activeId,
  optionIdPrefix,
  onHoverOption,
}: SearchGroupsProps) {
  const fallbackId = useId();
  const prefix = optionIdPrefix ?? fallbackId;
  let optionIndex = 0;
  const nextId = () => `${prefix}-opt-${optionIndex++}`;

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
      >
        <div className="ex-search-group-heading">{heading}</div>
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
      >
        <div className="ex-search-group-heading">{heading}</div>
        {rows.map((row) => {
          const id = nextId();
          const selected = activeId === id;
          return (
            <div
              key={`${groupKey}-${row.name}`}
              id={id}
              role="option"
              aria-disabled="true"
              aria-selected={selected}
              className={`ex-search-row is-inert${selected ? " is-selected" : ""}`}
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
