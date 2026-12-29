import { FolderLock } from "lucide-react";
import type { ShellRoute } from "../registry/types";
const route: ShellRoute = {
  id: "portfolio-mutual-funds-vault-promises", path: "/portfolio/mutual-funds/vault/promises",
  label: "Promise Book", title: "Promise Book", icon: FolderLock,
  section: null, order: 0, parentId: "portfolio-mutual-funds", layout: "app",
  scope: "family-or-member", status: "live",
  page: () => import("@/features/mira/promises/PromiseBook").then(m => ({ default: m.PromiseBook })),
};
export default route;
