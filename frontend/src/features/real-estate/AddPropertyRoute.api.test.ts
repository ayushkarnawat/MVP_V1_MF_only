import { afterEach, expect, it, vi } from "vitest";
import * as client from "@/lib/apiClient";
import { getPropertyDuplicates } from "./api";

afterEach(() => { client.invalidateApiCache(); vi.restoreAllMocks(); });
it("checks duplicates with exact price and owner without a cached result", async () => {
  const response = { properties: [{ id: "existing", name: "Mira", type: "flat", pin: "411045", invested: "7500000.25" }] };
  const fetcher = vi.spyOn(client, "cachedFetch").mockResolvedValue(Response.json(response));
  expect(await getPropertyDuplicates({ pin: "411045", type: "flat", price: "7500000.25", member_ids: "member-2" })).toEqual(response);
  const [url, options] = fetcher.mock.calls[0];
  expect(new URL(url).pathname + new URL(url).search).toBe("/real-estate/properties/duplicates?pin=411045&type=flat&price=7500000.25&member_ids=member-2");
  expect(options?.cache).toBe("no-store");
});
