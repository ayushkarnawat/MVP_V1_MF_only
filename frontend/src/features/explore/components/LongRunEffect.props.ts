import type { LongRun } from "../types";

export type LongRunEffectProps = { longRun: LongRun | null; reason: "plan_or_ter_unknown" | null; planLabel: string };
