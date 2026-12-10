import { expect, it } from "vitest";
import { assetsSharedCopy } from "./assetsSharedCopy";

it("holds W1 wording separately pending copy approval", () => {
  expect(assetsSharedCopy.todoCopy.returnsExclude).toBe("Returns exclude {count} {holdings} without a cost ({value})");
  expect(assetsSharedCopy.addCost).toBe("Add a cost");
  expect(assetsSharedCopy.estimateDisclaimer).toBe("Not a valuation; not for tax, loan, legal or sale purposes");
});
