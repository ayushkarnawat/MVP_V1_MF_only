import { savePromise } from "../miraApi";

/** One pitch is saved once, however often and wherever "Save to Promise Book" is pressed. A failed save may be tried again. */
const saves = new Map<string, Promise<void>>();

export function savePromiseOnce(pitchId: string, promised?: string): Promise<void> {
  const known = saves.get(pitchId);
  if (known) return known;
  const save = savePromise({ pitch_id: pitchId, ...(promised ? { promised } : {}) }).then(() => {});
  saves.set(pitchId, save);
  save.catch(() => saves.delete(pitchId));
  return save;
}

/** After a delete the same pitch may be saved again. */
export function forgetSavedPromises() {
  saves.clear();
}
