import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { AddGoldFlow } from "./AddGoldFlow";
import { EtfStep } from "./EtfStep";
import { GoldTypeStep } from "./GoldTypeStep";
import etfSearch from "./fixtures/gold_etf_search.json";
import physical from "./fixtures/gold_holding_physical.json";
import rough from "./fixtures/gold_rough_prompt.json";

afterEach(cleanup);

const members = physical.holding.owners.map((o) => ({ id: o.member_id, name: o.name }));

it("passes rough prompt remainder (total minus added fine grams) to RoughEntryPrompt (G8/W2-1)", () => {
  render(
    <AddGoldFlow
      members={members}
      initialStep={3}
      initialValues={{ gold_type: "physical", member_id: members[0].id }}
      reviewData={physical}
      roughPrompt={rough}
      onSave={vi.fn()}
      onCancel={vi.fn()}
    />,
  );
  const yesButton = screen.getByRole("button", { name: /Yes, take it out of the rough entry/ });
  expect(yesButton).toHaveTextContent("(about 120.04 g left)");
  expect(yesButton).not.toHaveTextContent("(about 175 g left)");
});

it("clamps rough prompt remainder to 0 g when added fine grams exceed rough entry", () => {
  render(
    <AddGoldFlow
      members={members}
      initialStep={3}
      initialValues={{ gold_type: "physical", member_id: members[0].id }}
      reviewData={physical}
      roughPrompt={{ ...rough, fine_grams: "20" }}
      onSave={vi.fn()}
      onCancel={vi.fn()}
    />,
  );
  const yesButton = screen.getByRole("button", { name: /Yes, take it out of the rough entry/ });
  expect(yesButton).toHaveTextContent("(about 0 g left)");
});

it("updates the ETF search input to the picked scheme name (G5-1)", async () => {
  const onSearch = vi.fn().mockResolvedValue(etfSearch);
  render(<EtfStep value={{}} onSearch={onSearch} onChange={vi.fn()} />);
  const searchbox = screen.getByRole("searchbox", { name: /Investment name/ });
  fireEvent.change(searchbox, { target: { value: "Gold" } });
  await waitFor(() => expect(onSearch).toHaveBeenCalledWith("Gold"));
  const scheme = etfSearch.schemes[0];
  fireEvent.click(await screen.findByRole("button", { name: scheme.name }));
  expect(searchbox).toHaveValue(scheme.name);
});

it("does not ask for Units twice on the ETF step inside AddGoldFlow (G5-2)", () => {
  render(
    <AddGoldFlow
      members={members}
      initialStep={2}
      initialValues={{
        gold_type: "etf",
        member_id: members[0].id,
        scheme_id: etfSearch.schemes[0].scheme_id,
        scheme: etfSearch.schemes[0],
      }}
      onSave={vi.fn()}
      onCancel={vi.fn()}
    />,
  );
  expect(screen.queryByLabelText("Units *")).not.toBeInTheDocument();
});

it("shows Held in only after Physical gold is selected (G3-2)", () => {
  const view = render(<GoldTypeStep members={members} value={{}} onChange={vi.fn()} />);
  expect(screen.queryByLabelText("Held in")).not.toBeInTheDocument();
  view.rerender(<GoldTypeStep members={members} value={{ gold_type: "sgb" }} onChange={vi.fn()} />);
  expect(screen.queryByLabelText("Held in")).not.toBeInTheDocument();
  view.rerender(<GoldTypeStep members={members} value={{ gold_type: "physical" }} onChange={vi.fn()} />);
  expect(screen.getByLabelText("Held in")).toBeInTheDocument();
});
