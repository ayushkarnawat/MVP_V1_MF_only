import { Compass } from "lucide-react";
import type { ShellRoute } from "../registry/types";

const route: ShellRoute = {
  id: "explore-amc",
  path: "/explore/amcs/:amcKey",
  label: "Explore",
  icon: Compass,
  section: null,
  order: 0,
  parentId: "explore",
  layout: "app",
  scope: "family-or-member",
  status: "live",
  title: "Explore",
  page: () => import("../../features/explore/AmcPage").then(m => ({ default: m.AmcPage })),
};

export default route;
