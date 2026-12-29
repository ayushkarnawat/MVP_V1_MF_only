import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "@/lib/apiClient";
import { x1 } from "./fixtures/x1";
import * as miraApi from "./miraApi";
import { SheetHost } from "./SheetHost";

beforeEach(() => vi.restoreAllMocks());

describe("SheetHost", () => {
  it("fetches the sheet; Show all 14 asks for the same sheet with more in it", async () => {
    const get = vi.spyOn(miraApi, "getSheet").mockResolvedValue(x1.sheet!);
    const onDo = vi.fn();
    render(<SheetHost sheet="second_you" memberId="m1" onDo={onDo} onClose={vi.fn()} />);
    fireEvent.click(await screen.findByRole("button", { name: "Show all 14" }));
    await waitFor(() => expect(get).toHaveBeenCalledTimes(2));
    expect(get.mock.calls[0].slice(0, 2)).toEqual(["second_you", { id: undefined, member_id: "m1" }]);
    expect(get.mock.calls[1].slice(0, 2)).toEqual(["second_you", { id: "all", member_id: "m1" }]);
    expect(onDo).not.toHaveBeenCalled();
  });

  it("says what went wrong and can still be closed", async () => {
    vi.spyOn(miraApi, "getSheet").mockRejectedValue(new ApiError(500, { message: "This is not ready yet." }));
    const onClose = vi.fn();
    render(<SheetHost sheet="second_you" memberId={null} onDo={vi.fn()} onClose={onClose} />);
    expect(await screen.findByRole("alert")).toHaveTextContent("This is not ready yet.");
    fireEvent.click(screen.getByRole("button", { name: "Close" }));
    expect(onClose).toHaveBeenCalled();
  });
});
