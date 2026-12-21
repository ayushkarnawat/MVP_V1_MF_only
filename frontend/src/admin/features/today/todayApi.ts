import { adminFetch } from "../../lib/adminApi";
import type { AdminMe, TodayPage } from "../../lib/adminTypes";

export function fetchToday(): Promise<TodayPage> { return adminFetch<TodayPage>("/today"); }
export function fetchMe(): Promise<AdminMe> { return adminFetch<AdminMe>("/me"); }
export function signOut(): Promise<void> { return adminFetch<void>("/sign-out", { method: "POST" }); }
export function extendSession(): Promise<void> { return adminFetch<void>("/session/extend", { method: "POST" }); }
