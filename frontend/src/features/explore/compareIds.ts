export const COMPARE_MAX = 3;

export function normaliseCompareIds(ids: readonly string[]): string[] {
  return [...new Set(ids.map(id => id.trim()).filter(Boolean))];
}

export function parseCompareIds(search: string): { ids: string[]; tooMany: boolean } {
  const ids = normaliseCompareIds((new URLSearchParams(search).get("ids") ?? "").split(","));
  return { ids: ids.slice(0, COMPARE_MAX), tooMany: ids.length > COMPARE_MAX };
}
