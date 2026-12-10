import { Coins } from "lucide-react";
import { paths } from "../nav/paths";
import type { ShellRoute } from "../registry/types";

const route: ShellRoute = {
  id: "portfolio-gold",
  path: paths.gold(),
  label: "Gold",
  icon: Coins,
  section: "portfolio",
  order: 4,
  layout: "app",
  scope: "family-or-member",
  status: "placeholder",
  title: "Gold",
  page: () => import("../layout/PlaceholderPage"),
};

export default route;

