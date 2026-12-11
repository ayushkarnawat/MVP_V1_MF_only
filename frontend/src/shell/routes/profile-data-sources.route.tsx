import { Database } from "lucide-react";
import { dataSourcesCopy } from "../../features/assets-shared/dataSourcesCopy";
import { paths } from "../nav/paths";
import type { ShellRoute } from "../registry/types";

const route: ShellRoute = {
  id: "profile-data-sources",
  path: paths.dataSources(),
  label: dataSourcesCopy.heading,
  icon: Database,
  section: null,
  order: 0,
  parentId: "profile",
  layout: "app",
  scope: "none",
  status: "live",
  title: dataSourcesCopy.heading,
  page: () => import("../../features/assets-shared/DataSourcesRoute"),
};
export default route;
