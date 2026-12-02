import { ShieldCheck } from "lucide-react";
import { paths } from "../nav/paths";
import type { ShellRoute } from "../registry/types";

const route: ShellRoute = {
  id: "profile-folio-health",
  path: paths.profileFolioHealth(),
  label: "Folio health",
  icon: ShieldCheck,
  section: null,
  order: 0,
  parentId: "profile",
  layout: "app",
  scope: "none",
  status: "live",
  title: "Folio health",
  page: () => import("../wrappers/FolioHealthWrapper"),
};

export default route;
