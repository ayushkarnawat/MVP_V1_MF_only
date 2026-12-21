import type { TaxInfoResponse } from "./taxInfoTypes";

export const taxInfoSharma: TaxInfoResponse = {
  members: [
    { member_id: "10000000-0000-4000-8000-000000000001", name: "Rahul Sharma", initial: "R", regime: "new", slab_rate: "0.30", income_band: "up_to_50l", residency: "resident", surcharge_rate: "0.00", updated_at: "2026-12-01T09:00:00Z" },
    { member_id: "10000000-0000-4000-8000-000000000002", name: "Priya Sharma", initial: "P", regime: "new", slab_rate: "0.20", income_band: "up_to_50l", residency: "resident", surcharge_rate: "0.00", updated_at: "2026-12-01T09:00:00Z" },
    { member_id: "10000000-0000-4000-8000-000000000003", name: "Asha Sharma", initial: "A", regime: "old", slab_rate: null, income_band: null, residency: "resident", surcharge_rate: null, updated_at: null },
  ],
  choices: {
    slabs: { new: ["0", "0.05", "0.10", "0.15", "0.20", "0.25", "0.30"], old: ["0", "0.05", "0.20", "0.30"] },
    bands: [["up_to_50l", "0", "0"], ["50l_1cr", "0.10", "0.10"], ["1cr_2cr", "0.15", "0.15"], ["2cr_5cr", "0.25", "0.25"], ["above_5cr", "0.25", "0.37"]],
  },
  rules_version: "v2026.1",
};
export const taxInfoEmpty: TaxInfoResponse = {
  ...taxInfoSharma,
  members: taxInfoSharma.members.map(member => ({ ...member, regime: null, slab_rate: null, income_band: null, residency: null, surcharge_rate: null, updated_at: null })),
};
export const taxInfoSaveError = new Error("Couldn't save. Try again.");
