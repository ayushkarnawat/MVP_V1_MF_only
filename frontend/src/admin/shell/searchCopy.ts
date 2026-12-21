// NEW (fix/admin-rc7): the top search's states had no wording before; supplied for owner review.
export const searchCopy = {
  resultsLabel: "Search results",
  searchingUsers: "Looking for user accounts…",
  noMatch: (query: string) =>
    `Nothing matches “${query}”. Try a page name (Settings, Users, Content, Jobs, System), a setting key such as explore.score_visible, a fund house, or a user's email, phone or name.`,
  panBlocked: "PAN is never searchable.",
} as const;
