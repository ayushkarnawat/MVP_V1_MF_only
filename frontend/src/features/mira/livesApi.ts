import { askMira, miraFetch } from "./miraApi";
import type { Goal, Lang, LivesIn, LivesOut, OneLife, PageContext, Turn } from "./types";

export async function getGoals(signal?: AbortSignal): Promise<Goal[]> {
  const res = await miraFetch("/mira/goals", { signal });
  return (await res.json()) as Goal[];
}

export async function saveGoals(goals: Goal[]): Promise<Goal[]> {
  const res = await miraFetch("/mira/goals", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(goals),
  });
  return (await res.json()) as Goal[];
}

export async function runLives(body: LivesIn, signal?: AbortSignal): Promise<LivesOut> {
  const res = await miraFetch("/mira/lives", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
  return (await res.json()) as LivesOut;
}

export async function getOneLife(body: LivesIn & { life: number }, signal?: AbortSignal): Promise<OneLife> {
  const res = await miraFetch("/mira/lives/one", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
  return (await res.json()) as OneLife;
}

export function parseOwnGoal(
  text: string,
  page: PageContext,
  language: Lang,
  signal: AbortSignal,
): Promise<Turn> {
  return askMira(
    { text, page, language, source: "typed" },
    { onStep: () => {}, signal },
  );
}
