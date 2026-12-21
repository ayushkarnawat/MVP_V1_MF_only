import { describe, expect, it } from "vitest";
import {
  indexVisible,
  MIN_SECTIONS_FOR_INDEX,
  SECTION_LISTS,
  sectionsForTab,
  type MfTabId,
} from "./pageSections";

const ALL_TABS: MfTabId[] = [
  "overview",
  "performance",
  "allocation",
  "holdings",
  "transactions",
  "overlap",
  "tax-and-gains",
  "what-if",
  "vault",
  "journal",
  "analytics",
];

describe("pageSections", () => {
  it("declares Portfolio at a glance first and keeps the existing Overview sections in order", () => {
    expect(sectionsForTab("overview")[0]).toEqual({
      id: "overview-at-a-glance", title: "Portfolio at a glance", anchor: "overview-at-a-glance", tier: "standard",
    });
    expect(sectionsForTab("overview").slice(1).map(section => section.id)).toEqual([
      "overview-value-over-time", "overview-sips", "overview-mutual-funds", "overview-amc-allocation", "overview-family-members", "overview-quick-insights",
    ]);
  });
  it("every tab has a list", () => {
    expect(Object.keys(SECTION_LISTS).sort()).toEqual([...ALL_TABS].sort());
    for (const tab of ALL_TABS) {
      expect(Array.isArray(SECTION_LISTS[tab])).toBe(true);
      expect(sectionsForTab(tab)).toEqual(SECTION_LISTS[tab]);
    }
  });

  it("ids and anchors are unique across all tabs", () => {
    const all = ALL_TABS.flatMap(tab => sectionsForTab(tab));
    const ids = all.map(s => s.id);
    const anchors = all.map(s => s.anchor);
    expect(new Set(ids).size).toBe(ids.length);
    expect(new Set(anchors).size).toBe(anchors.length);
  });

  it("anchors are lower-case slugs prefixed by their tab id", () => {
    for (const tab of ALL_TABS) {
      for (const section of sectionsForTab(tab)) {
        expect(section.anchor).toMatch(/^[a-z0-9-]+$/);
        expect(section.anchor.startsWith(`${tab}-`)).toBe(true);
      }
    }
  });

  it("counts include three Holdings sections, one Tax & Gains summary and no Journal sections", () => {
    expect(sectionsForTab("overview")).toHaveLength(7);
    expect(sectionsForTab("performance")).toHaveLength(3);
    expect(sectionsForTab("allocation")).toHaveLength(4);
    expect(sectionsForTab("holdings")).toHaveLength(3);
    expect(sectionsForTab("tax-and-gains" as MfTabId)).toHaveLength(1);
    expect(sectionsForTab("journal")).toHaveLength(0);
    expect(sectionsForTab("transactions")).toHaveLength(2);
    expect(sectionsForTab("overlap")).toHaveLength(4);
    expect(sectionsForTab("journal")).toEqual([]);
    expect(sectionsForTab("analytics")).toHaveLength(4);
  });

  it("indexVisible includes Holdings and excludes the single-section tax tab, Journal and Transactions", () => {
    expect(MIN_SECTIONS_FOR_INDEX).toBe(3);
    expect(indexVisible("overview")).toBe(true);
    expect(indexVisible("performance")).toBe(true);
    expect(indexVisible("allocation")).toBe(true);
    expect(indexVisible("holdings")).toBe(true);
    expect(indexVisible("tax-and-gains" as MfTabId)).toBe(false);
    expect(indexVisible("journal")).toBe(false);
    expect(indexVisible("transactions")).toBe(false);
    expect(indexVisible("overlap")).toBe(true);
    expect(indexVisible("analytics")).toBe(true);
  });

  it("overlap titles carry no leading number", () => {
    for (const section of sectionsForTab("overlap")) {
      expect(section.title).not.toMatch(/^\d+\./);
    }
  });

  it("declares the exact Tax & Gains summary and X-Ray as the third Holdings section", () => {
    expect(sectionsForTab("tax-and-gains" as MfTabId)).toEqual([
      { id: "tax-and-gains-summary", title: "Tax & Gains summary, current tax year", anchor: "tax-and-gains-summary", tier: "standard" },
    ]);
    expect(sectionsForTab("holdings")[2]).toEqual({
      id: "holdings-xray", title: "X-Ray", anchor: "holdings-xray", tier: "standard",
    });
  });

  it("anchor equals id", () => {
    for (const tab of ALL_TABS) {
      for (const section of sectionsForTab(tab)) {
        expect(section.anchor).toBe(section.id);
        expect(section.tier).toBe("standard");
      }
    }
  });
});
