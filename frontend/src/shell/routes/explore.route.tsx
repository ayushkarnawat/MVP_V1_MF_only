import { Compass } from "lucide-react";
import type { ShellRoute } from "../registry/types";

const route: ShellRoute = {
  id: "explore",
  path: "/explore",
  label: "Explore",
  icon: Compass,
  section: "main",
  order: 3,
  layout: "app",
  scope: "family-or-member",
  status: "placeholder",
  title: "Explore",
  page: () => import("../layout/PlaceholderPage"),
};

export default route;
