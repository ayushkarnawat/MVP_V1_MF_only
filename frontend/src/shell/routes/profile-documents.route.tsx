import { FileText } from "lucide-react";
import type { ShellRoute } from "../registry/types";

const route: ShellRoute = {
  id: "profile-documents",
  path: "/profile/documents",
  label: "Documents",
  icon: FileText,
  section: null,
  order: 0,
  parentId: "profile",
  layout: "app",
  scope: "none",
  status: "live",
  title: "Documents",
  page: () => import("../../features/profile-v2/pages/ProfileDocumentsPage"),
};

export default route;
