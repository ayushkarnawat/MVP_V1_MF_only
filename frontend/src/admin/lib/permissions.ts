import type { AdminMe } from "./adminTypes";

export function can(me: AdminMe, permission: string): boolean {
  return me.permissions.includes(permission);
}
