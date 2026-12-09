const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
// The Admin site does not use Intl; the date arrives as YYYY-MM-DD, so format it by hand ("30 Nov 2026").
const formatDate = (iso: string) => `${Number(iso.slice(8, 10))} ${MONTHS[Number(iso.slice(5, 7)) - 1]} ${iso.slice(0, 4)}`;

export const scorerReviewCopy = {
  title: "Scorer review",
  subtitle: "Funds whose new score moved more than 15 points from the last published one. The old score keeps showing until you decide.",
  count: (n: number) => `${n} ${n === 1 ? "score" : "scores"} waiting for your review`,
  asOf: (date: string | null) => date ? `as of ${formatDate(date)}` : "",
  headers: ["Fund", "Plan", "Last published", "New score", "Move", "Why held"],
  keepOld: "Keep old scores",
  publishSelected: "Publish selected",
  publishTitle: (n: number) => `Publish ${n} ${n === 1 ? "score" : "scores"}`,
  publishBody: "The new scores replace the last published ones for everyone.",
  reason: "Reason",
  cancel: "Cancel",
  publish: "Publish",
  empty: "Nothing is waiting for your review.",
  // DRAFT COPY: these states have no SV6 drawing.
  keepTitle: (n: number) => `Keep ${n} old ${n === 1 ? "score" : "scores"}`,
  keepBody: "The last published scores keep showing for everyone.",
  keep: "Keep",
  NEW_saved: "Score review saved.",
  NEW_error: "Could not save this score review. Try again.",
} as const;
