import { Compass } from "lucide-react";
import type { ShellRoute } from "../registry/types";

const route: ShellRoute = {
  id: "explore-stock",
  path: "/explore/stocks/:isin",
  label: "Explore",
  icon: Compass,
  section: null,
  order: 0,
  parentId: "explore",
  layout: "app",
  scope: "family-or-member",
  status: "live",
  title: "Explore",
  page: () => import("../../features/explore/StockFundsPage"),
};

export default route;
