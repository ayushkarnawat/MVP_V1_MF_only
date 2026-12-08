import { Compass } from "lucide-react";
import type { ShellRoute } from "../registry/types";

// Behind login like every shell route: App renders the shell only for a signed-in, onboarded user (owner, 8 Dec, H4-13).
const route: ShellRoute = {
  id: "explore-methodology",
  path: "/explore/methodology",
  label: "Explore",
  icon: Compass,
  section: null,
  order: 0,
  parentId: "explore",
  layout: "app",
  scope: "family-or-member",
  status: "live",
  title: "Explore",
  page: () => import("../../features/explore/components/MethodologyPage").then(m => ({ default: m.MethodologyPage })),
};

export default route;
