import { miraFetch } from "./miraApi";
import type { Goal, GoalDraft, LivesIn, LivesOut, LivesSetup, OneLife } from "./types";

async function send<T>(path: string, method: "GET" | "POST" | "PUT", body?: unknown, signal?: AbortSignal): Promise<T> {
  const res = await miraFetch(path, {
    method,
    signal,
    ...(body === undefined ? {} : { headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }),
  });
  return (await res.json()) as T;
}

export const getLivesSetup = (memberId: string | null, signal?: AbortSignal) =>
  send<LivesSetup>(`/mira/lives/setup${memberId ? `?member_id=${encodeURIComponent(memberId)}` : ""}`, "GET", undefined, signal);
export const getGoals = (signal?: AbortSignal) => send<Goal[]>("/mira/goals", "GET", undefined, signal);
/** Replaces the whole list, so always start from a list that was just read. */
export const saveGoals = (goals: Goal[]) => send<Goal[]>("/mira/goals", "PUT", goals);
/** Reads a goal from the user's own words. `draft` is what is known so far. Nothing is saved. */
export const readGoal = (text: string, draft?: GoalDraft, signal?: AbortSignal) =>
  send<GoalDraft>("/mira/goals/read", "POST", { text, draft }, signal);
export const runLives = (body: LivesIn, signal?: AbortSignal) => send<LivesOut>("/mira/lives", "POST", body, signal);
export const getOneLife = (body: LivesIn & { life: number }, signal?: AbortSignal) =>
  send<OneLife>("/mira/lives/one", "POST", body, signal);
