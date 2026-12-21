import { Building2 } from "lucide-react";
import { paths } from "../nav/paths";
import type { ShellRoute } from "../registry/types";

const route: ShellRoute = {
  id: "portfolio-real-estate-property",
  path: paths.property(":id").replace("%3Aid", ":id"),
  label: "Real Estate",
  icon: Building2,
  section: null,
  parentId: "portfolio-real-estate",
  order: 5,
  layout: "app",
  scope: "family-or-member",
  status: "live",
  title: "Real Estate",
  page: () => import("../../features/real-estate/PropertyDetailRoute"),
};

export default route;
