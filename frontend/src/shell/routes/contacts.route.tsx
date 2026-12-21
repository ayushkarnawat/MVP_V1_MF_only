import { BookUser } from "lucide-react";
import type { ShellRoute } from "../registry/types";

const route: ShellRoute = {
  id: "contacts",
  path: "/contacts",
  label: "Contacts",
  icon: BookUser,
  section: "footer",
  order: 1.5,
  layout: "app",
  scope: "family-or-member",
  status: "live",
  title: "Contacts",
  page: () => import("../../features/contacts/ContactsPage").then((m) => ({ default: m.ContactsPage })),
};

export default route;
