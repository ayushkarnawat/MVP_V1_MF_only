import { ChartPie } from "lucide-react";
import type { ShellRoute } from "../registry/types";

const route: ShellRoute = {
  id: "portfolio-mutual-funds-holdings-xray",
  path: "/portfolio/mutual-funds/holdings/x-ray",
  label: "Holdings",
  icon: ChartPie,
  section: null,
  order: 0,
  parentId: "portfolio-mutual-funds",
  layout: "app",
  scope: "family-or-member",
  status: "live",
  title: "Holdings",
  page: () => import("../../features/mutual-funds/holdings/HoldingsPage"),
};

export default route;
