import type { AumFlows, FlowPoint } from "../types";

export type FlowsChartProps = { series: readonly FlowPoint[]; basis: AumFlows["basis"] };
