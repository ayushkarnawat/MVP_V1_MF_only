import { expect, it } from "vitest";
import { screenerSchema } from "../types";
import screener_ranked from "./screener_ranked.json";
import screener_empty from "./screener_empty.json";

it("screener_ranked satisfies the wire contract", () => { expect(screenerSchema.check(screener_ranked, "screener_ranked")).toEqual([]); });
it("screener_empty satisfies the wire contract", () => { expect(screenerSchema.check(screener_empty, "screener_empty")).toEqual([]); });
