import { type Schema, arr, either, lit, nullable, obj, str } from "../../individual-fund/fixtures/schema";
import type { HomeCategoryShare, HomePortfolioPending, HomePortfolioReady } from "../types";

const count: Schema<number> = { check: (value, path) => typeof value === "number" && Number.isInteger(value) && value >= 0
  ? [] : [`${path}: expected count`] };
const percentage: Schema<string> = { check: (value, path) => typeof value === "string" && /^(?:\d{1,2}\.\d{2}|100\.00)$/.test(value)
  ? [] : [`${path}: expected two-place percentage`] };
const timestamp: Schema<string> = { check: (value, path) => typeof value === "string"
  && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$/.test(value)
  && Number.isFinite(Date.parse(value)) ? [] : [`${path}: expected timestamp`] };
const date: Schema<string> = { check: (value, path) => {
  if (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return [`${path}: expected date`];
  const parsed = Date.parse(`${value}T00:00:00Z`);
  return Number.isFinite(parsed) && new Date(parsed).toISOString().slice(0, 10) === value ? [] : [`${path}: invalid date`];
} };
const share = obj<HomeCategoryShare>({ label: str, share_pct: percentage });
export const homePortfolioSchema = either(
  obj<HomePortfolioReady>({ status: lit("ready"), scope_label: str, funds_held: count, categories: count,
    largest_category: nullable(share), allocation: arr(share), not_held_categories: arr(str),
    as_of: nullable(date), computed_at: timestamp }),
  obj<HomePortfolioPending>({ status: lit("no_portfolio", "not_ready"), scope_label: str, computed_at: timestamp }),
);
