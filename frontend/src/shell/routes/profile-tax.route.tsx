import { User } from "lucide-react";
import type { ShellRoute } from "../registry/types";

const route: ShellRoute = {
  id: "profile-tax",
  path: "/profile/tax",
  label: "Tax Information",
  icon: User,
  section: null,
  order: 0,
  parentId: "profile",
  layout: "app",
  scope: "none",
  status: "live",
  title: "Tax Information",
  // The built Tax Information page (the old "coming soon" TaxPage stays in comingSoonPages, unused).
  page: () => import("../../features/profile-v2/tax/TaxInformationRoute"),
};

export default route;

