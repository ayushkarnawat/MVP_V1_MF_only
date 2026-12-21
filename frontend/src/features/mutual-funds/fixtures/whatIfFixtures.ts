import type { WhatIfScreenData, FundSearchResult } from "../whatif/whatIfTypes";
import { TAX_UNAVAILABLE, SURCHARGE_NOT_INCLUDED, RECENT_PRICE_MISSING } from "../whatif/whatIfCopy";
// Invented mockup data. Financial values arrive as decimal strings.
// Projection year 2 is 44,864 (P3 Conflict 6), displayed as 0.4 lakh.
export const comparePdf = {
  "step": "compare",
  "member": {
    "id": "00000000-0000-4000-8000-000000000001",
    "name": "Rahul Sharma"
  },
  "members": [
    {
      "id": "00000000-0000-4000-8000-000000000001",
      "name": "Rahul Sharma"
    },
    {
      "id": "00000000-0000-4000-8000-000000000002",
      "name": "Priya Sharma"
    },
    {
      "id": "00000000-0000-4000-8000-000000000003",
      "name": "Asha Sharma"
    }
  ],
  "scope": "00000000-0000-4000-8000-000000000001",
  "draft": {
    "memberId": "00000000-0000-4000-8000-000000000001",
    "sells": [
      {
        "scheme_id": "00000000-0000-4000-8000-000000000004",
        "folio_id": null,
        "by": "amount",
        "value": "1000000"
      }
    ],
    "buys": [
      {
        "scheme_id": "00000000-0000-4000-8000-000000000005",
        "pct": "60"
      },
      {
        "scheme_id": "00000000-0000-4000-8000-000000000006",
        "pct": "40"
      }
    ],
    "keepCagr": "11",
    "switchCagr": "13",
    "horizonYears": "10",
    "overrides": {
      "exit_loads": [],
      "no_exit_load": [],
      "exemption_used": null
    }
  },
  "request": {
    "member_id": "00000000-0000-4000-8000-000000000001",
    "sells": [
      {
        "scheme_id": "00000000-0000-4000-8000-000000000004",
        "folio_id": null,
        "by": "amount",
        "value": "1000000"
      }
    ],
    "buys": [
      {
        "scheme_id": "00000000-0000-4000-8000-000000000005",
        "pct": "60"
      },
      {
        "scheme_id": "00000000-0000-4000-8000-000000000006",
        "pct": "40"
      }
    ],
    "keep_cagr": "0.11",
    "switch_cagr": "0.13",
    "horizon_years": 10,
    "overrides": {
      "exit_loads": [],
      "no_exit_load": [],
      "exemption_used": null
    },
    "sale_date": "2026-11-20"
  },
  "response": {
    "stage": "compare",
    "lots": [
      {
        "scheme_id": "00000000-0000-4000-8000-000000000004",
        "scheme_name": "Beacon Large Cap Fund",
        "nav_date": "2026-11-20",
        "nav": "100",
        "holding_value": "1482600",
        "folios": 2,
        "lots": [
          {
            "folio_id": "00000000-0000-4000-8000-000000000009",
            "purchase_date": "2017-01-12",
            "units": "1000.000",
            "cost": "195000",
            "grandfathered_cost": "260000",
            "value": "410000",
            "long_term": true,
            "load": "0",
            "load_ends_in": null,
            "becomes_long_in": null
          },
          {
            "folio_id": "00000000-0000-4000-8000-000000000009",
            "purchase_date": "2023-03-15",
            "units": "1121.951",
            "cost": "320000",
            "grandfathered_cost": null,
            "value": "460000",
            "long_term": true,
            "load": "0",
            "load_ends_in": null,
            "becomes_long_in": null
          },
          {
            "folio_id": "00000000-0000-4000-8000-000000000009",
            "purchase_date": "2026-06-10",
            "units": "317.073",
            "cost": "100000",
            "grandfathered_cost": null,
            "value": "130000",
            "long_term": false,
            "load": "1300",
            "load_ends_in": 202,
            "becomes_long_in": 203
          }
        ],
        "facts": [
          "Lot 3: exit load ends in 202 days",
          "Lot 3: becomes long-term in 203 days"
        ]
      }
    ],
    "blocked": [],
    "needs_input": [],
    "withheld": null,
    "costs": {
      "sale_value": "1000000",
      "exit_load": "1300",
      "stt": "10",
      "long_tax": "20625",
      "short_tax": "5740",
      "slab_tax": "0",
      "surcharge": "0",
      "cess": "1055",
      "tax_total": "27420",
      "stamp_duty": "49",
      "reinvestable": "971221",
      "total_costs": "28779",
      "total_costs_pct": "2.9",
      "rules": {
        "sale_value": "3 lots, FIFO",
        "exit_load": "Lot 3: 1% × ₹1,30,000",
        "stt": "0.001% on an equity fund sale",
        "long_tax": "(₹2,90,000 − ₹1,25,000 exempt) × 12.5%",
        "short_tax": "₹28,700 × 20%",
        "cess": "4% of ₹26,365",
        "stamp_duty": "0.005%"
      }
    },
    "settings_used": {
      "exemption_used": "0",
      "exemption_source": "tax_and_gains",
      "income_band_text": "Up to ₹50 lakh: no surcharge",
      "rates_as_on": "2026-11-20",
      "rule_version": "v2026.1"
    },
    "buy_amounts": [
      {
        "scheme_id": "00000000-0000-4000-8000-000000000005",
        "name": "Crest Flexi Cap Fund",
        "plan_label": "Direct · Growth",
        "pct": "60",
        "amount": "582733"
      },
      {
        "scheme_id": "00000000-0000-4000-8000-000000000006",
        "name": "Delta Large & Mid Cap Fund",
        "plan_label": "Direct · Growth",
        "pct": "40",
        "amount": "388488"
      }
    ],
    "result": {
      "rows": [
        {
          "label": "Invested today",
          "keep": "1000000",
          "switch": "971221",
          "difference": "-28779"
        },
        {
          "label": "Yearly return (you entered)",
          "keep": "11.0",
          "switch": "13.0",
          "difference": "2.0"
        },
        {
          "label": "Value after 10 years",
          "keep": "2839421",
          "switch": "3296875",
          "difference": "457454"
        },
        {
          "label": "Tax if sold in year 10",
          "keep": "264475",
          "switch": "286085",
          "difference": "21610"
        },
        {
          "label": "After-tax value",
          "keep": "2574946",
          "switch": "3010790",
          "difference": "435844"
        }
      ],
      "break_even_pct": "11.15",
      "break_even_exact": "11.1528",
      "equal_returns_keep_ahead_by": "33234",
      "difference_per_year_pct": "1.58",
      "grid": [
        [
          "170000",
          "377000",
          "603000",
          "847000",
          "1111000"
        ],
        [
          "-27000",
          "181000",
          "406000",
          "650000",
          "914000"
        ],
        [
          "-241000",
          "-33000",
          "192000",
          "435844",
          "700000"
        ],
        [
          "-473000",
          "-265000",
          "-40000",
          "204000",
          "468000"
        ],
        [
          "-724000",
          "-516000",
          "-291000",
          "-47000",
          "217000"
        ]
      ],
      "grid_keep_axis": [
        "9",
        "10",
        "11",
        "12",
        "13"
      ],
      "grid_switch_axis": [
        "10",
        "11",
        "12",
        "13",
        "14"
      ],
      "projection": [
        "26966",
        "44864",
        "67213",
        "94826",
        "128646",
        "169769",
        "219462",
        "279196",
        "350669",
        "435844"
      ]
    },
    "facts": [],
    "disclaimer": "This is a calculator, not a recommendation. You choose the funds and the returns. Nothing here suggests what to buy or sell.",
    "standard_line": "Estimates are not guaranteed. Tax figures are indicative. Mutual fund investments are subject to market risks."
  }
} satisfies WhatIfScreenData;

export const sellStepBeacon = { ...comparePdf, step: "sell", draft: { ...comparePdf.draft, buys: [], keepCagr: "", switchCagr: "" }, request: { ...comparePdf.request, buys: [], keep_cagr: null, switch_cagr: null }, response: { ...comparePdf.response, stage: "lots", result: null } } satisfies WhatIfScreenData;

export const taxRuleMissing = { ...sellStepBeacon, response: {
  ...sellStepBeacon.response, costs: null, result: null, buy_amounts: [],
  unavailable_funds: [{ scheme_id: comparePdf.request.sells[0].scheme_id,
    scheme_name: "Beacon Large Cap Fund", member_id: comparePdf.member.id, text: TAX_UNAVAILABLE }],
  withheld: { reason: "tax_rule_missing", text: TAX_UNAVAILABLE },
} } satisfies WhatIfScreenData;
export const recentPriceMissing = { ...sellStepBeacon, response: {
  ...sellStepBeacon.response, lots: [], costs: null, result: null, buy_amounts: [],
  withheld: { reason: "recent_price_missing", text: RECENT_PRICE_MISSING },
} } satisfies WhatIfScreenData;
export const surchargeNotIncluded = { ...comparePdf, response: {
  ...comparePdf.response, surcharge_notice: SURCHARGE_NOT_INCLUDED,
} } satisfies WhatIfScreenData;

export const replacementCrestDelta = { ...comparePdf, step: "replace", draft: { ...comparePdf.draft, keepCagr: "", switchCagr: "" }, request: { ...comparePdf.request, keep_cagr: null, switch_cagr: null }, response: { ...comparePdf.response, stage: "costs", result: null } } satisfies WhatIfScreenData;

export const costsPdf = { ...comparePdf, step: "costs", draft: { ...comparePdf.draft, keepCagr: "", switchCagr: "" }, request: { ...comparePdf.request, keep_cagr: null, switch_cagr: null }, response: { ...comparePdf.response, stage: "costs", result: null } } satisfies WhatIfScreenData;

export const assumptionsEmpty = { ...comparePdf, step: "assumptions", draft: { ...comparePdf.draft, keepCagr: "", switchCagr: "" }, request: { ...comparePdf.request, keep_cagr: null, switch_cagr: null }, response: { ...comparePdf.response, stage: "costs", result: null } } satisfies WhatIfScreenData;

export const exitLoadUnknown = { ...comparePdf, step: "costs", draft: { ...comparePdf.draft, keepCagr: "", switchCagr: "" }, request: { ...comparePdf.request, keep_cagr: null, switch_cagr: null }, response: { ...comparePdf.response, stage: "costs", needs_input: [{"kind": "exit_load", "scheme_id": "00000000-0000-4000-8000-000000000004", "scheme_name": "Beacon Large Cap"}], withheld: {"reason": "exit_load_unknown", "text": "We don't have Beacon Large Cap's exit load."}, costs: null, result: null } } satisfies WhatIfScreenData;

export const slabMissing = { ...comparePdf, step: "costs", draft: { ...comparePdf.draft, keepCagr: "", switchCagr: "" }, request: { ...comparePdf.request, keep_cagr: null, switch_cagr: null }, response: { ...comparePdf.response, stage: "costs", withheld: {"reason": "slab_missing", "text": "add your slab"}, costs: { ...comparePdf.response.costs, tax_total: null, reinvestable: null }, result: null } } satisfies WhatIfScreenData;

export const blockedUnits = { ...comparePdf, step: "sell", draft: { ...comparePdf.draft, keepCagr: "", switchCagr: "" }, request: { ...comparePdf.request, keep_cagr: null, switch_cagr: null }, response: { ...comparePdf.response, stage: "lots", blocked: [{"scheme_id": "00000000-0000-4000-8000-000000000007", "scheme_name": "Echo ELSS Tax Saver", "folio_id": "00000000-0000-4000-8000-000000000010", "lot_label": "3 SIP lots", "units": "100", "value": "62400", "reason": "elss_lock_in", "until": "2027-03-14", "fix": "3-year ELSS lock-in, per instalment"}, {"scheme_id": "00000000-0000-4000-8000-000000000004", "scheme_name": "Beacon Large Cap", "folio_id": "00000000-0000-4000-8000-000000000010", "lot_label": "opening balance", "units": "200", "value": "118000", "reason": "unknown_date", "until": null, "fix": "Upload a full-history statement"}, {"scheme_id": "00000000-0000-4000-8000-000000000008", "scheme_name": "Delta Short Duration", "folio_id": "00000000-0000-4000-8000-000000000010", "lot_label": "1 folio", "units": "300", "value": "210000", "reason": "pledged", "until": null, "fix": "Shown only when MF Central data has it"}], result: null } } satisfies WhatIfScreenData;

export const familyScope = { ...comparePdf, step: "sell", member: null, scope: "family", draft: { ...comparePdf.draft, memberId: null, sells: [], buys: [], keepCagr: "", switchCagr: "" }, request: { ...comparePdf.request, buys: [], keep_cagr: null, switch_cagr: null }, response: { ...comparePdf.response, stage: "lots", result: null } } satisfies WhatIfScreenData;

export const fundSearchResults = [
  {
    "scheme_id": "00000000-0000-4000-8000-000000000005",
    "name": "Crest Flexi Cap Fund",
    "plan_label": "Direct \u00b7 Growth"
  },
  {
    "scheme_id": "00000000-0000-4000-8000-000000000006",
    "name": "Delta Large & Mid Cap Fund",
    "plan_label": "Direct \u00b7 Growth"
  }
] satisfies FundSearchResult[];
