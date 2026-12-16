export const dataSourcesCopy = {
  breadcrumb: "Profile › Data sources",
  heading: "Where gold and property numbers come from",
  columns: ["Data", "Source", "Used for", "Updated"],
  dataLabels: {
    amfi: "Mutual fund NAVs",
    rbi: "Gold & SGB rates",
    nhb: "City house indices",
    india_post: "PIN directory",
    maharashtra: "Ready Reckoner rates",
    delhi: "Circle rates",
  } as Record<string, string>,
  notYetLoaded: "Not yet loaded",
  disclaimer:
    "The Unifolio gold rate and index estimates are our own estimates from the public sources above. They are not valuations and are not for tax, loan, legal or sale purposes.",
} as const;
