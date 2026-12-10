import { Building2 } from "lucide-react";
import { paths } from "../nav/paths";
import type { ShellRoute } from "../registry/types";

const route: ShellRoute = {
  id: "portfolio-real-estate",
  path: paths.realEstate(),
  label: "Real Estate",
  icon: Building2,
  section: "portfolio",
  order: 5,
  layout: "app",
  scope: "family-or-member",
  status: "live",
  title: "Real Estate",
  page: () => import("../../features/real-estate/RealEstateDashboardRoute"),
};

export default route;

