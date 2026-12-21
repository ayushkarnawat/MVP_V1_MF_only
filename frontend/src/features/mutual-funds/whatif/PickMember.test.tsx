import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { PickMember } from "./PickMember";
import { familyScope } from "../fixtures/whatIfFixtures";
it("asks whose funds to test and returns the selected member id", () => {
  const onPickMember = vi.fn(); render(<PickMember members={familyScope.members} onPickMember={onPickMember} />);
  expect(screen.getByTestId("mf-wi-pick-member")).toHaveTextContent("Whose funds do you want to test?");
  fireEvent.click(screen.getByRole("button", { name: /Rahul/ })); expect(onPickMember).toHaveBeenCalledWith(familyScope.members[0].id);
});
