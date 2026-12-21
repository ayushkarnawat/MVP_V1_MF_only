import { expect, it } from "vitest";
import { paths } from "@/shell/nav/paths";
import { COMPARE_MAX, normaliseCompareIds, parseCompareIds } from "./compareIds";

it("normalises blanks and duplicates in first occurrence order without truncation", () => {
  expect(COMPARE_MAX).toBe(3);
  expect(normaliseCompareIds([" b ", "", "a", "b", "  ", "c", "d"])).toEqual(["b", "a", "c", "d"]);
});
it.each(["?ids=a,b,c", "ids=a,b,c", "?ids=a%2Cb%2Cc", "?ids=a,b,c&ids=d"])("parses the first ids parameter: %s", search => {
  expect(parseCompareIds(search)).toEqual({ ids: ["a", "b", "c"], tooMany: false });
});
it("signals too many distinct ids while keeping the first three", () => {
  expect(parseCompareIds("?ids=a,a,%20b%20,c,d")).toEqual({ ids: ["a", "b", "c"], tooMany: true });
});
it.each(["", "?scope=family", "?ids=", "?ids=,%20,"])("parses empty or absent ids: %s", search => {
  expect(parseCompareIds(search)).toEqual({ ids: [], tooMany: false });
});
it.each([["a"], ["a", "b"], ["a /", "b", "c"]])("round trips compare addresses %j", (...ids) => {
  expect(parseCompareIds(new URL(paths.explore.compare(ids), "https://example.test").search).ids).toEqual(ids);
});
