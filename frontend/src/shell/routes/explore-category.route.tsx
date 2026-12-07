import { Compass } from "lucide-react";
import type { ShellRoute } from "../registry/types";

const route: ShellRoute = {
  id: "explore-category",
  path: "/explore/categories/:categoryKey",
  label: "Explore",
  icon: Compass,
  section: null,
  order: 0,
  parentId: "explore",
  layout: "app",
  scope: "family-or-member",
  status: "placeholder",
  title: "Explore",
  page: () => import("../layout/PlaceholderPage"),
};

export default route;
