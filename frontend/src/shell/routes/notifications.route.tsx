import { Bell } from "lucide-react";
import { paths } from "../nav/paths";
import type { ShellRoute } from "../registry/types";

const route: ShellRoute = {
  id: "notifications",
  path: paths.notifications(),
  label: "Notifications",
  icon: Bell,
  section: null,
  order: 0,
  layout: "app",
  scope: "none",
  status: "live",
  title: "Notifications",
  page: () => import("../../features/notifications/NotificationsPage"),
};

export default route;
