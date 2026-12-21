import { Calculator } from "lucide-react";
import type { ShellRoute } from "../registry/types";

const route: ShellRoute = {
  id: "portfolio-mutual-funds-tax-and-gains", path: "/portfolio/mutual-funds/tax-and-gains",
  label: "Tax & Gains", title: "Tax & Gains", icon: Calculator,
  section: null, order: 0, parentId: "portfolio-mutual-funds", layout: "app",
  scope: "family-or-member", status: "live",
  page: () => import("../../features/mutual-funds/tax-gains/TaxGainsHost").then(m => ({ default: m.TaxGainsHost })),
};
export default route;
