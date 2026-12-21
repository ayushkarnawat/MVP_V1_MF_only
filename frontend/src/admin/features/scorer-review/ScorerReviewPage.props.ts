import type { HeldPayload } from "./types";

export interface ScorerReviewPageProps {
  initialData?: HeldPayload;
  me?: { permissions: string[] };
}

export const scorerReviewTestIds = {
  page: "scorer-review-page",
  count: "scorer-review-count",
  table: "scorer-review-table",
  row: (schemeId: string) => `scorer-review-row-${schemeId}`,
  select: (schemeId: string) => `scorer-review-select-${schemeId}`,
  publish: "scorer-review-publish",
  keep: "scorer-review-keep",
  dialog: "scorer-review-dialog",
  reason: "scorer-review-reason",
  confirm: "scorer-review-confirm",
  cancel: "scorer-review-cancel",
  empty: "scorer-review-empty",
  error: "scorer-review-error",
} as const;
