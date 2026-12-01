function normalise(name: string): string {
  return name.toLowerCase().replace(/\p{P}/gu, "").replace(/\s+/g, " ").trim();
}

export function sameNameAs(existingNames: readonly string[], typed: string): string | null {
  const name = normalise(typed);
  return name ? existingNames.find(existing => normalise(existing) === name) ?? null : null;
}
