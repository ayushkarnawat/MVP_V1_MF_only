import { exploreCopy as copy } from "../exploreCopy";
import { LimitedDataTip } from "./LimitedDataTip";
import type { RowLimitedDataProps } from "./RowLimitedData.props";

const FLAG_MESSAGES: ReadonlyArray<readonly [string, string]> = [
  ["ter", copy.states.expenseMissing],
  ["manager", copy.states.managerMissing],
  ["holdings", copy.states.holdingsUnavailable],
];

export function limitedDataMessages(flags: ReadonlyArray<string>): string[] {
  const present = new Set(flags);
  const messages: string[] = [];
  for (const [code, sentence] of FLAG_MESSAGES) {
    if (present.has(code)) {
      messages.push(sentence);
    }
  }
  return messages;
}

export function RowLimitedData({ flags }: RowLimitedDataProps) {
  const missing = limitedDataMessages(flags);
  if (missing.length === 0) {
    return null;
  }

  return <LimitedDataTip missing={missing} />;
}
