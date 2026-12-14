import type { ReportCard as ReportCardData, ReportUnavailable } from "../types";

export type ReportCardProps = { card: ReportCardData | ReportUnavailable; categoryLabel: string };
