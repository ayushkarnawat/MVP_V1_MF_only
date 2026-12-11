import { Building2 } from "lucide-react";
import { paths } from "../nav/paths";
import type { ShellRoute } from "../registry/types";
import { realEstateAddCopy } from "../../features/real-estate/realEstateAddCopy";

const route: ShellRoute = {
  id: "portfolio-real-estate-add",
  path: paths.realEstateAdd(),
  label: realEstateAddCopy.dialogTitle,
  icon: Building2,
  section: null,
  order: 5,
  layout: "app",
  scope: "family-or-member",
  status: "live",
  title: realEstateAddCopy.dialogTitle,
  page: () => import("../../features/real-estate/AddPropertyRoute"),
};

export default route;
