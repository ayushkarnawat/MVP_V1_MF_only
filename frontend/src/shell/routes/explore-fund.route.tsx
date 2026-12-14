import { Compass } from "lucide-react";
import type { ShellRoute } from "../registry/types";

const route: ShellRoute = {
  id: "explore-fund",
  path: "/explore/funds/:schemeId",
  label: "Explore",
  icon: Compass,
  section: null,
  order: 0,
  parentId: "explore",
  layout: "app",
  scope: "family-or-member",
  status: "live",
  title: "Explore",
  page: () => import("../../features/explore/ExploreFundPage").then(m => ({ default: m.ExploreFundPage })),
};

export default route;
