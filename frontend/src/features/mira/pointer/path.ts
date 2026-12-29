export interface Point2D {
  x: number;
  y: number;
}

export function buildPointerPath(from: Point2D, to: Point2D): string {
  const dx = to.x - from.x;
  const dy = to.y - from.y;
  const cx1 = Math.round(from.x + dx * 0.33);
  const cy1 = Math.round(from.y + dy * 0.15);
  const cx2 = Math.round(from.x + dx * 0.8);
  const cy2 = Math.round(from.y + dy * 0.5);
  return `M${Math.round(from.x)} ${Math.round(from.y)}C${cx1} ${cy1} ${cx2} ${cy2} ${Math.round(to.x)} ${Math.round(to.y)}`;
}

/**
 * Mira "go" only presses links and tabs, never a button that saves,
 * deletes, consents or signs (data-mira-go="no" or type="submit" stops it).
 */
export function canMiraGo(el: HTMLElement | null): boolean {
  if (!el) return false;
  if (el.closest('[data-mira-go="no"]')) return false;
  if (el instanceof HTMLButtonElement && el.type === "submit") return false;
  if (el instanceof HTMLInputElement && el.type === "submit") return false;
  if (el.getAttribute("type") === "submit") return false;

  const tag = el.tagName.toLowerCase();
  if (tag === "a") return true;
  if (el.getAttribute("role") === "tab") return true;
  if (el.closest("[data-tab]") && tag !== "button") return true;
  return false;
}

export function findGoTarget(container: HTMLElement | null): HTMLElement | null {
  if (!container) return null;
  if (canMiraGo(container)) return container;
  const candidates = container.querySelectorAll<HTMLElement>('a, [role="tab"], [data-tab], button');
  for (const el of candidates) {
    if (canMiraGo(el)) return el;
  }
  return null;
}
