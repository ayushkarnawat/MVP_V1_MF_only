import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import type { FieldSource } from "./contactsTypes";
import { FieldSourceTag } from "./FieldSourceTag";

it.each<[FieldSource, string]>([
  ["amfi", "AMFI"], ["sebi", "SEBI"], ["irdai", "IRDAI"],
  ["directory", "Directory"], ["auto", "Auto"], ["you", "You"],
])("labels the %s source", (source, label) => {
  render(<FieldSourceTag source={source} />);
  expect(screen.getByTestId("mf-c-field-tag")).toHaveAttribute("data-source", source);
  expect(screen.getByTestId("mf-c-field-tag")).toHaveTextContent(label);
});
