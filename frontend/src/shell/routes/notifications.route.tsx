import { Bell } from "lucide-react";
import type { ShellRoute } from "../registry/types";

const route: ShellRoute = {
  id: "notifications",
  path: "/notifications",
  label: "Notifications",
  icon: Bell,
  section: null,
  order: 0,
  parentId: null,
  layout: "app",
  scope: "none",
  status: "live",
  title: "Notifications",
  page: () => import("../../features/notifications/NotificationsPage"),
};

export default route;
