import type { TaxGainsResponse, TaxGainsScreenData, LotLine } from "../tax-gains/taxGainsTypes";
import { TAX_GAINS_COPY } from "../tax-gains/taxGainsCopy";
// 07 and RX/03 invented display data. Unknown sales are excluded from totals.
const data = {
  "tax_year": "2026-27",
  "year_label": "FY 2026-27 (Apr–Mar)",
  "available_years": [
    "2026-27"
  ],
  "rule_version": "v2026.1",
  "rule_reviewed": true,
  "parts": [
    {
      "member_id": "00000000-0000-4000-8000-000000000001",
      "name": "Rahul",
      "estimate": {
        "member_id": "00000000-0000-4000-8000-000000000001",
        "buckets": {
          "equity_st": "42300",
          "equity_lt": "186400",
          "slab": "0",
          "other_lt": "0"
        },
        "exemption": "125000",
        "exempt_used": "125000",
        "lt_taxable": "61400",
        "lines": [
          {
            "key": "ltcg_above_exemption",
            "amount": "7675",
            "rate": "0.125"
          },
          {
            "key": "equity_stcg",
            "amount": "8460",
            "rate": "0.20"
          },
          {
            "key": "slab_gains",
            "amount": "0",
            "rate": null
          },
          {
            "key": "cess",
            "amount": "645.40",
            "rate": "0.04"
          }
        ],
        "total": "16780.40",
        "slab_missing": false,
        "slab_gain_untaxed": "0"
      },
      "realised": [
        {
          "id": "00000000-0000-4000-8000-000000000101",
          "member_id": "00000000-0000-4000-8000-000000000001",
          "scheme_id": "00000000-0000-4000-8000-000000000201",
          "folio_id": "00000000-0000-4000-8000-000000000301",
          "fund": "Beacon Large Cap",
          "amc": "Beacon MF",
          "bought": "2018-01-14",
          "sold": "2026-06-12",
          "units": "1210.400",
          "cost": "194100",
          "value": "320600",
          "grandfathered": true,
          "term": "long",
          "gain": "126500",
          "long_term_on": null,
          "rule_version": "v2026.1"
        },
        {
          "id": "00000000-0000-4000-8000-000000000102",
          "member_id": "00000000-0000-4000-8000-000000000001",
          "scheme_id": "00000000-0000-4000-8000-000000000202",
          "folio_id": "00000000-0000-4000-8000-000000000302",
          "fund": "Alpha Flexi Cap",
          "amc": "Alpha MF",
          "bought": "2022-08-05",
          "sold": "2026-06-12",
          "units": "420.115",
          "cost": "162000",
          "value": "221900",
          "grandfathered": false,
          "term": "long",
          "gain": "59900",
          "long_term_on": null,
          "rule_version": "v2026.1"
        },
        {
          "id": "00000000-0000-4000-8000-000000000103",
          "member_id": "00000000-0000-4000-8000-000000000001",
          "scheme_id": "00000000-0000-4000-8000-000000000203",
          "folio_id": "00000000-0000-4000-8000-000000000303",
          "fund": "Crest Mid Cap",
          "amc": "Crest MF",
          "bought": "2026-02-03",
          "sold": "2026-09-18",
          "units": "880.000",
          "cost": "210000",
          "value": "252300",
          "grandfathered": false,
          "term": "short",
          "gain": "42300",
          "long_term_on": "2027-02-04",
          "rule_version": "v2026.1"
        }
      ],
      "unrealised": [
        {
          "id": "00000000-0000-4000-8000-000000000105",
          "member_id": "00000000-0000-4000-8000-000000000001",
          "scheme_id": "00000000-0000-4000-8000-000000000205",
          "folio_id": "00000000-0000-4000-8000-000000000305",
          "fund": "Beacon Large Cap",
          "amc": "Beacon MF",
          "bought": "2020-02-01",
          "sold": null,
          "units": "5000.000",
          "cost": "1000000",
          "value": "1892400",
          "grandfathered": false,
          "term": "long",
          "gain": "892400",
          "long_term_on": null,
          "rule_version": "v2026.1"
        },
        {
          "id": "00000000-0000-4000-8000-000000000106",
          "member_id": "00000000-0000-4000-8000-000000000001",
          "scheme_id": "00000000-0000-4000-8000-000000000206",
          "folio_id": "00000000-0000-4000-8000-000000000306",
          "fund": "Crest Mid Cap",
          "amc": "Crest MF",
          "bought": "2026-02-03",
          "sold": null,
          "units": "1500.000",
          "cost": "400000",
          "value": "543510",
          "grandfathered": false,
          "term": "short",
          "gain": "143510",
          "long_term_on": "2027-02-04",
          "rule_version": "v2026.1"
        }
      ],
      "unknown": [],
      "income": [],
      "tds_total": "0"
    }
  ],
  "by_amc": [
    {
      "amc": "Beacon MF",
      "long_term": "126500",
      "short_term": "0",
      "lt_pct": "97.3077",
      "st_pct": "0"
    },
    {
      "amc": "Alpha MF",
      "long_term": "59900",
      "short_term": "0",
      "lt_pct": "46.0769",
      "st_pct": "0"
    },
    {
      "amc": "Crest MF",
      "long_term": "0",
      "short_term": "42300",
      "lt_pct": "0",
      "st_pct": "32.5385"
    }
  ],
  "slab_missing_names": [],
  "slab_missing": [],
  "nav_date": "2026-11-25",
  "statements_to": "2026-10-31",
  "has_sales": true,
  "tiles": {
    "realised_st": "42300",
    "realised_lt": "186400",
    "lt_exempt": "125000",
    "lt_taxable": "61400",
    "estimated_tax": "16780.40",
    "unrealised": "1035910",
    "unrealised_lt": "892400",
    "unrealised_st": "143510",
    "rates": {
      "equity_stcg": "0.200000",
      "equity_ltcg": "0.125000",
      "cess": "0.040000"
    },
    "exemption": "125000"
  },
  "realised_st": "42300",
  "realised_lt": "186400",
  "lt_exempt": "125000",
  "lt_taxable": "61400",
  "estimated_tax": "16780.40",
  "unrealised": "1035910",
  "unrealised_lt": "892400",
  "unrealised_st": "143510"
} satisfies TaxGainsResponse;
const unknownLot = {
  "id": "00000000-0000-4000-8000-000000000104",
  "member_id": "00000000-0000-4000-8000-000000000003",
  "scheme_id": "00000000-0000-4000-8000-000000000204",
  "folio_id": "00000000-0000-4000-8000-000000000304",
  "fund": "Delta Short Duration",
  "amc": "Delta MF",
  "bought": null,
  "sold": "2026-10-02",
  "units": "310.220",
  "cost": null,
  "value": "352800",
  "grandfathered": false,
  "term": "unknown",
  "gain": null,
  "long_term_on": null,
  "rule_version": "v2026.1"
} satisfies LotLine;
export const report: TaxGainsScreenData = { data, scope: "family", mfcentral: false, showCreateReportHint: false, status: "ready" };
export const unknownDates: TaxGainsScreenData = { ...report, data: { ...data, parts: [...data.parts, { ...data.parts[0], member_id: unknownLot.member_id, name: "Asha", realised: [], unrealised: [], unknown: [unknownLot], estimate: { ...data.parts[0].estimate, member_id: unknownLot.member_id, total: "0", lines: [], buckets: { equity_st: "0", equity_lt: "0", slab: "0", other_lt: "0" }, exempt_used: "0", lt_taxable: "0" } }] } };
export const unknownDatesMfcOn: TaxGainsScreenData = { ...unknownDates, mfcentral: true };
export const slabNotSet: TaxGainsScreenData = { ...report, data: { ...data, slab_missing_names: ["Rahul"], slab_missing: [{ member_id: data.parts[0].member_id, name: "Rahul" }], parts: [{ ...data.parts[0], estimate: { ...data.parts[0].estimate, slab_missing: true, slab_gain_untaxed: "10000", lines: data.parts[0].estimate.lines.map(line => line.key === "slab_gains" ? { ...line, amount: null } : line) } }] } };
export const noSales: TaxGainsScreenData = { ...report, data: { ...data, has_sales: false, realised_st: "0", realised_lt: "0", lt_exempt: "0", lt_taxable: "0", estimated_tax: "0", by_amc: [], tiles: { ...data.tiles, realised_st: "0", realised_lt: "0", lt_exempt: "0", lt_taxable: "0", estimated_tax: "0" }, parts: [{ ...data.parts[0], realised: [], estimate: { ...data.parts[0].estimate, total: "0", exempt_used: "0", lt_taxable: "0", buckets: { equity_st: "0", equity_lt: "0", slab: "0", other_lt: "0" }, lines: data.parts[0].estimate.lines.map(line => ({ ...line, amount: "0" })) } }] } };
export const createReportHint: TaxGainsScreenData = { ...report, showCreateReportHint: true };

export const taxRuleMissing = { ...report, data: { ...data,
  realised_st: null, realised_lt: null, lt_exempt: null, lt_taxable: null, estimated_tax: null, by_amc: [],
  tiles: { ...data.tiles, realised_st: null, realised_lt: null, lt_exempt: null, lt_taxable: null, estimated_tax: null },
  unavailable_funds: [{ scheme_id: data.parts[0].realised[0].scheme_id, scheme_name: "Beacon Large Cap",
    member_id: data.parts[0].member_id, text: TAX_GAINS_COPY.taxUnavailable }],
  parts: data.parts.map(part => ({ ...part, estimate: { ...part.estimate, total: null,
    exempt_used: null, lt_taxable: null, buckets: { equity_st: null, equity_lt: null, slab: null, other_lt: null },
    lines: part.estimate.lines.map(line => ({ ...line, amount: null })) } })),
} } satisfies TaxGainsScreenData;
export const surchargeNotIncluded = { ...report, data: { ...data,
  parts: data.parts.map(part => ({ ...part, estimate: { ...part.estimate,
    surcharge_notice: TAX_GAINS_COPY.surchargeNotIncluded } })),
} } satisfies TaxGainsScreenData;
// Tax D4: one member's sale and one holding can't be worked out; the other totals still show.
export const partialTotals = { ...report, data: { ...data,
  partial: true, realised_partial: true, unrealised_partial: true,
  not_included: [
    { member_id: unknownLot.member_id, member_name: "Asha", scheme_id: unknownLot.scheme_id, fund: "Delta Short Duration",
      kind: "sold", reason: "unknown_date", text: "The purchase date or cost of these units is not known.",
      units: "310.220", value: "352800.00", lots: 1 },
    { member_id: data.parts[0].member_id, member_name: "Rahul", scheme_id: "00000000-0000-4000-8000-000000000205",
      fund: "Crest Index", kind: "held", reason: "price_missing", text: "We don't have a recent price for this fund.",
      units: "12.500", value: null, lots: 2 },
  ],
  parts: [{ ...data.parts[0], estimate: { ...data.parts[0].estimate, partial: false } },
    { ...data.parts[0], member_id: unknownLot.member_id, name: "Asha", realised: [], unrealised: [], unknown: [unknownLot],
      estimate: { ...data.parts[0].estimate, member_id: unknownLot.member_id, partial: true, total: null, exempt_used: null,
        lt_taxable: null, buckets: { equity_st: null, equity_lt: null, slab: null, other_lt: null },
        lines: data.parts[0].estimate.lines.map(line => ({ ...line, amount: null })) } }],
} } satisfies TaxGainsScreenData;
export const ratesMissing = { ...report, data: { ...data,
  tiles: { ...data.tiles, rates: { equity_stcg: null, equity_ltcg: null, cess: null } },
} } satisfies TaxGainsScreenData;
export const withSlabRate = { ...report, data: { ...data,
  parts: [{ ...data.parts[0], estimate: { ...data.parts[0].estimate,
    lines: data.parts[0].estimate.lines.map(line => line.key === "slab_gains" ? { ...line, amount: "3000.00", rate: "0.30" } : line) } }],
} } satisfies TaxGainsScreenData;
