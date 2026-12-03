import { Calculator } from "lucide-react";
import type { ShellRoute } from "../registry/types";

const route: ShellRoute = {
  id: "portfolio-mutual-funds-what-if", path: "/portfolio/mutual-funds/what-if",
  label: "What-If", title: "What-If", icon: Calculator,
  section: null, order: 0, parentId: "portfolio-mutual-funds", layout: "app",
  scope: "family-or-member", status: "live",
  page: () => import("../../features/mutual-funds/whatif/WhatIfHost").then(m => ({ default: m.WhatIfHost })),
};
export default route;
