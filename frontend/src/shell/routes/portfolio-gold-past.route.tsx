import { Coins } from "lucide-react";
import { goldCopy } from "../../features/gold/goldCopy";
import { paths } from "../nav/paths";
import type { ShellRoute } from "../registry/types";

const route: ShellRoute = {
  id: "portfolio-gold-past",
  path: paths.goldPast(),
  label: goldCopy.pastHoldings,
  icon: Coins,
  section: null,
  parentId: "portfolio-gold",
  order: 4,
  layout: "app",
  scope: "family-or-member",
  status: "live",
  title: goldCopy.pastHoldings,
  page: async () => ({ default: (await import("../../features/gold/GoldHoldingRoute")).GoldPastRoute }),
};
export default route;
