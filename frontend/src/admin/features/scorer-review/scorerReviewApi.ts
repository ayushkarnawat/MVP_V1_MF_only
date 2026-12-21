import { adminFetch } from "../../lib/adminApi";
import type { ChangedResponse, HeldPayload, ReviewBody } from "./types";

export function fetchHeld(): Promise<HeldPayload> {
  return adminFetch("/scorer-v2/held");
}

export function publishHeld(body: ReviewBody): Promise<ChangedResponse> {
  return adminFetch("/scorer-v2/publish", { method: "POST", body: JSON.stringify(body) });
}

export function keepHeld(body: ReviewBody): Promise<ChangedResponse> {
  return adminFetch("/scorer-v2/keep", { method: "POST", body: JSON.stringify(body) });
}
