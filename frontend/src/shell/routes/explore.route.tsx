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
  status: "live",
  title: "Explore",
  page: () => import("../../features/explore/ExplorePage").then(m => ({ default: m.ExplorePage })),
};

export default route;
