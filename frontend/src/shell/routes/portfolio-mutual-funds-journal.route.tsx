import { PenLine } from "lucide-react";
import type { ShellRoute } from "../registry/types";

const route: ShellRoute = {
  id: "portfolio-mutual-funds-journal",
  path: "/portfolio/mutual-funds/journal",
  label: "Journal",
  icon: PenLine,
  section: null,
  order: 0,
  parentId: "portfolio-mutual-funds",
  layout: "app",
  scope: "family-or-member",
  status: "live",
  title: "Journal",
  page: () => import("../../features/journal/JournalPage").then(m => ({ default: m.JournalPage })),
};

export default route;
