export function flagEnabled(me: { flags?: Record<string, boolean> } | null, key: string): boolean {
  return me?.flags?.[key] === true;
}
