export type TaxRegime = "new" | "old";
export type IncomeBand = "up_to_50l" | "50l_1cr" | "1cr_2cr" | "2cr_5cr" | "above_5cr";
export interface TaxProfileInput {
  regime: TaxRegime | null;
  slab_rate: string | null;
  income_band: IncomeBand | null;
  residency: "resident" | "nri" | null;
}
export interface TaxProfileView extends TaxProfileInput {
  member_id: string;
  surcharge_rate: string | null;
  updated_at: string | null;
}
export interface TaxInfoMember extends TaxProfileView { name: string; initial: string }
export interface TaxInfoResponse {
  members: TaxInfoMember[];
  choices: {
    slabs: Record<TaxRegime, string[]>;
    bands: [IncomeBand, string, string][];
  };
  rules_version: string;
}
// Implementation belongs to the API owner; this is the Task 9 consumer contract.
export interface TaxInfoApi {
  fetchTaxProfiles(): Promise<TaxInfoResponse>;
  saveTaxProfile(memberId: string, body: TaxProfileInput): Promise<TaxProfileView>;
}
