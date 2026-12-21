import { Coins } from "lucide-react";
import { goldCopy } from "../../features/gold/goldCopy";
import { paths } from "../nav/paths";
import type { ShellRoute } from "../registry/types";

const route: ShellRoute = {
  id: "portfolio-gold-holding",
  path: `${paths.gold()}/holdings/:id`,
  label: goldCopy.title,
  icon: Coins,
  section: null,
  parentId: "portfolio-gold",
  order: 4,
  layout: "app",
  scope: "family-or-member",
  status: "live",
  title: goldCopy.title,
  page: () => import("../../features/gold/GoldHoldingRoute"),
};
export default route;
