import { Coins } from "lucide-react";
import { goldCopy } from "../../features/gold/goldCopy";
import { paths } from "../nav/paths";
import type { ShellRoute } from "../registry/types";

const route: ShellRoute = {
  id: "portfolio-gold-add",
  path: paths.goldAdd(),
  label: goldCopy.add,
  icon: Coins,
  section: null,
  parentId: "portfolio-gold",
  order: 4,
  layout: "app",
  scope: "family-or-member",
  status: "live",
  title: goldCopy.add,
  page: () => import("../../features/gold/AddGoldRoute"),
};
export default route;
