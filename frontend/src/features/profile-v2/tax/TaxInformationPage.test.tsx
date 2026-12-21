import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { TaxInformationPage } from "./TaxInformationPage";
import * as api from "./taxInfoApi";
import { taxInfoEmpty, taxInfoSaveError, taxInfoSharma } from "./taxInfoFixtures";
import { TAX_INFO_COPY as copy } from "./taxInfoCopy";
import type { TaxProfileInput } from "./taxInfoTypes";

vi.mock("./taxInfoApi", () => ({ fetchTaxProfiles: vi.fn(), saveTaxProfile: vi.fn() }));
afterEach(() => { cleanup(); vi.resetAllMocks(); });
beforeEach(() => {
  vi.mocked(api.fetchTaxProfiles).mockResolvedValue(structuredClone(taxInfoSharma));
  vi.mocked(api.saveTaxProfile).mockImplementation(async (member_id: string, body: TaxProfileInput) => ({ ...body, member_id, surcharge_rate: "0.00", updated_at: "2026-12-02T09:00:00Z" }));
});
function mount() { return render(<MemoryRouter><TaxInformationPage /></MemoryRouter>); }
async function rows() { return screen.findAllByTestId("mf-ti-member-row"); }

it("loads the family, exact title and intro, initials, regimes and slabs without a placeholder", async () => {
  mount(); const members = await rows();
  expect(members).toHaveLength(3);
  expect(screen.getByRole("heading", { name: "Tax Information" })).toBeVisible();
  expect(screen.getByText("Used only to estimate tax on your gains. Indicative, not advice.")).toBeVisible();
  expect(screen.getByText(copy.explanation)).toBeVisible();
  expect(screen.getByText(copy.standardLine)).toBeVisible();
  for (const [index, name, initial, regime, slab] of [
    [0, "Rahul Sharma", "R", "New regime", "Slab: 30%"],
    [1, "Priya Sharma", "P", "New regime", "Slab: 20%"],
    [2, "Asha Sharma", "A", "Old regime", "Slab: Not set"],
  ] as const) {
    const row = within(members[index]);
    expect(row.getByText(name)).toBeVisible();
    expect(row.getByTestId("mf-ti-avatar")).toHaveTextContent(initial);
    expect(row.getByRole("button", { name: regime })).toHaveAttribute("aria-pressed", "true");
    expect(row.getByTestId("mf-ti-slab")).toHaveTextContent(slab);
  }
  expect(screen.queryByText(/Coming soon/i)).not.toBeInTheDocument();
  expect(api.saveTaxProfile).not.toHaveBeenCalled();
});

it("saves each changed member once and leaves the unchanged member alone", async () => {
  mount(); const members = await rows();
  fireEvent.change(within(members[0]).getByTestId("mf-ti-band"), { target: { value: "50l_1cr" } });
  fireEvent.change(within(members[1]).getByTestId("mf-ti-residency"), { target: { value: "nri" } });
  const save = screen.getByTestId("mf-ti-save");
  expect(save).toHaveAttribute("data-clickable"); expect(save).toHaveAttribute("data-effect", "save");
  expect(save).toHaveAccessibleName("Save"); fireEvent.click(save);
  await waitFor(() => expect(api.saveTaxProfile).toHaveBeenCalledTimes(2));
  const [rahul, priya] = taxInfoSharma.members;
  expect(api.saveTaxProfile).toHaveBeenCalledWith(rahul.member_id, { regime: "new", slab_rate: "0.30", income_band: "50l_1cr", residency: "resident" });
  expect(api.saveTaxProfile).toHaveBeenCalledWith(priya.member_id, { regime: "new", slab_rate: "0.20", income_band: "up_to_50l", residency: "nri" });
  expect(await screen.findByText("Saved")).toBeVisible();
});

it("shows the save error and preserves the changed selection for retry", async () => {
  vi.mocked(api.saveTaxProfile).mockRejectedValue(taxInfoSaveError);
  mount(); const members = await rows(); const band = within(members[0]).getByTestId("mf-ti-band");
  fireEvent.change(band, { target: { value: "50l_1cr" } }); fireEvent.click(screen.getByTestId("mf-ti-save"));
  expect(await screen.findByTestId("mf-ti-error")).toHaveTextContent("Couldn't save. Try again.");
  expect(band).toHaveValue("50l_1cr"); expect(screen.queryByText("Saved", { exact: true })).not.toBeInTheDocument();
});

it("renders unset profiles without silently choosing a slab or saving defaults", async () => {
  vi.mocked(api.fetchTaxProfiles).mockResolvedValue(structuredClone(taxInfoEmpty));
  mount(); const members = await rows();
  for (const member of members) expect(within(member).getByTestId("mf-ti-slab")).toHaveTextContent("Slab: Not set");
  expect(api.saveTaxProfile).not.toHaveBeenCalled();
});

it("shows the resident-rules limitation when a member is NRI", async () => {
  const data = structuredClone(taxInfoSharma); data.members[1].residency = "nri";
  vi.mocked(api.fetchTaxProfiles).mockResolvedValue(data); mount(); await rows();
  expect(screen.getByText("We compute resident rules for now. NRI rules are not applied.")).toBeVisible();
});
