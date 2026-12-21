import { Compass } from "lucide-react";
import type { ShellRoute } from "../registry/types";

const route: ShellRoute = {
  id: "explore-watchlist",
  path: "/explore/watchlist",
  label: "Explore",
  icon: Compass,
  section: null,
  order: 0,
  parentId: "explore",
  layout: "app",
  scope: "family-or-member",
  status: "live",
  title: "Explore",
  page: () => import("../../features/explore/WatchlistPage"),
};

export default route;
