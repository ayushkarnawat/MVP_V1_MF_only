import { FolderLock } from "lucide-react";
import type { ShellRoute } from "../registry/types";
const route: ShellRoute = {
  id: "portfolio-mutual-funds-vault-by-folio", path: "/portfolio/mutual-funds/vault/by-folio",
  label: "Vault", title: "Vault", icon: FolderLock,
  section: null, order: 0, parentId: "portfolio-mutual-funds", layout: "app",
  scope: "family-or-member", status: "live",
  page: () => import("../../features/mutual-funds/vault/VaultScreen").then(m => ({ default: m.VaultScreen })),
};
export default route;
