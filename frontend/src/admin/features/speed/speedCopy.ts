export const speedCopy = {
  title: "Page speed",
  subtitle: "How long each part of the app took on our server, slowest first.",
  weekAriaLabel: "Week",
  weeks: [
    { value: "this", label: "This week" },
    { value: "last", label: "Last week" },
    { value: "4", label: "Last 4 weeks" },
  ] as const,
  tiles: {
    slowParts: "Slow parts",
    slowestPart: "Slowest part",
    slowRequests: "Slow requests",
  },
  heads: ["Page", "Part", "Average", "Slowest", "Slow", "Average, week before"],
  legend: "Slow means: a page part over 2 s, a statement over 20 s, an analytics rebuild over 30 s, a PDF over 1 min.",
  empty: "Nothing recorded for this week yet.",
} as const;
