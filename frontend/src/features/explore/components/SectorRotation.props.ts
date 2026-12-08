import type { SectorHistory, SectorMonths } from "../types";

export type SectorRotationProps = { rotation: SectorHistory["rotation"]; months: SectorMonths; onMonths: (months: SectorMonths) => void };
