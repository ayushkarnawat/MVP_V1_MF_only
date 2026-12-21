import { expect, it } from "vitest";
import { can } from "./permissions";
import type { AdminMe } from "./adminTypes";

const me: AdminMe = { id: "staff-1", name: "Alpha", email: "alpha@example.test", role: "owner", permissions: [], environment: "staging", idle_seconds_left: 1440, session_seconds_left: 28000, features: { mfcentral: false } };

it("uses granted permissions rather than the role name", () => {
  expect(can(me, "jobs.run")).toBe(false);
  expect(can({ ...me, role: "support", permissions: ["jobs.view"] }, "jobs.view")).toBe(true);
});
