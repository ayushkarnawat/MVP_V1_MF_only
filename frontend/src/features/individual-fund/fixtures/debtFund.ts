import type { CompositionResponse, SummaryResponse } from "../types";

// Synthetic FP/UK samples serialized by the Task 1 backend models with model_dump(mode="json").
// These are model wire samples; route capture remains the release wiring gate.
export const debtFunds: Record<"corporate" | "liquid" | "partial" | "noFile", { summary: SummaryResponse; composition: CompositionResponse }> = {
  "corporate": {
    "summary": {
      "status": "ready",
      "scope": "combined",
      "held": true,
      "held_by_other_members": [],
      "nav_as_of": "2026-10-31",
      "nav_stale": false,
      "has_history": true,
      "scheme": {
        "id": "071747b6-815b-5de7-9267-766303c96421",
        "name": "Alpha Corporate Bond Fund",
        "plan": "Direct",
        "category": "Debt Scheme - Corporate Bond Fund",
        "amc_name": "Alpha Mutual Fund"
      },
      "tiles": {
        "current_value": "2250.00",
        "share_of_portfolio_pct": "94.5378",
        "invested": "1600.00",
        "total_gain": "650.00",
        "total_gain_pct": "40.6250",
        "xirr": "0.1234",
        "expense_ratio": {
          "value": "0.70",
          "reference_period": "2026-09-30",
          "plan": "Direct"
        }
      },
      "details": {
        "units": "150.000",
        "average_nav": "10.6667",
        "current_nav": "15.0000",
        "invested": "1600.00",
        "current_value": "2250.00",
        "gain": "650.00",
        "gain_pct": "40.6250",
        "xirr": "0.1234",
        "first_investment": "2025-01-01",
        "last_investment": "2025-06-01",
        "opening_lot": null,
        "folios": [
          {
            "folio_id": "ec34b18e-27b6-5fd0-88e9-d04bf4136f0f",
            "member_id": "80008f0b-4cf4-5e83-b15a-b3122e6abbf2",
            "member_name": "ASHA RAO",
            "folio_masked": "XXXXX9183",
            "folio_number": "4400918/3"
          },
          {
            "folio_id": "e562b2b9-d43a-5957-bee6-8b1eb24de5df",
            "member_id": "c4083fcb-1e9f-50d6-b023-a1a17a1972d1",
            "member_name": "Dev Rao",
            "folio_masked": "XXXXX5678",
            "folio_number": "A12345678"
          }
        ]
      }
    },
    "composition": {
      "status": "ready",
      "scheme_id": "071747b6-815b-5de7-9267-766303c96421",
      "holdings_as_of": "2026-10-31",
      "age_tag": null,
      "stock_count": 64,
      "top10": [],
      "allocation": {
        "market_cap": [],
        "sector": [],
        "asset_type": []
      },
      "unclassified_pct": "0",
      "kind": "debt",
      "debt_profile": {
        "ytm": "7.38",
        "modified_duration": "3.10",
        "macaulay_duration": "3.31",
        "average_maturity": "4.20",
        "prc_rate_class": 3,
        "prc_credit_class": 2,
        "riskometer": 3,
        "basis": {
          "ytm": "file_footer",
          "modified_duration": "file_footer",
          "macaulay_duration": "file_footer",
          "average_maturity": "file_footer",
          "prc_rate_class": "file_footer",
          "prc_credit_class": "file_footer",
          "riskometer": "file_footer"
        },
        "as_of": {
          "ytm": "2026-10-31",
          "modified_duration": "2026-10-31",
          "macaulay_duration": "2026-10-31",
          "average_maturity": "2026-10-31",
          "prc_rate_class": "2026-10-31",
          "prc_credit_class": "2026-10-31",
          "riskometer": "2026-10-31"
        }
      },
      "allocation_rating": [
        {
          "key": "sovereign",
          "label": "Sovereign",
          "percentage": "22"
        },
        {
          "key": "aaa_a1plus",
          "label": "AAA & A1+",
          "percentage": "63"
        },
        {
          "key": "aa",
          "label": "AA",
          "percentage": "9"
        },
        {
          "key": "a_and_below",
          "label": "A & below",
          "percentage": "2"
        },
        {
          "key": "cash",
          "label": "Cash & TREPS",
          "percentage": "4"
        }
      ],
      "allocation_instrument": [
        {
          "key": "gsec",
          "label": "Government securities",
          "percentage": "22"
        },
        {
          "key": "bond",
          "label": "Corporate bonds",
          "percentage": "54"
        },
        {
          "key": "ncd",
          "label": "NCD",
          "percentage": "20"
        },
        {
          "key": "cash",
          "label": "Cash & TREPS",
          "percentage": "4"
        }
      ],
      "allocation_maturity": [
        {
          "key": "under_1",
          "label": "Under 1 year",
          "percentage": "14"
        },
        {
          "key": "1_to_3",
          "label": "1 to 3 years",
          "percentage": "38"
        },
        {
          "key": "3_to_5",
          "label": "3 to 5 years",
          "percentage": "27"
        },
        {
          "key": "5_to_10",
          "label": "5 to 10 years",
          "percentage": "15"
        },
        {
          "key": "over_10",
          "label": "Over 10 years",
          "percentage": "2"
        },
        {
          "key": "cash",
          "label": "Cash & TREPS",
          "percentage": "4"
        }
      ],
      "bond_top10": [
        {
          "instrument_name": "7.18% GOI 2033",
          "rating": "SOV",
          "rating_bucket": "sovereign",
          "instrument_kind": "gsec",
          "ytm": "6.52",
          "maturity_date": "2033-08-14",
          "percentage": "9.4"
        },
        {
          "instrument_name": "7.55% REC Ltd",
          "rating": "AAA",
          "rating_bucket": "aaa_a1plus",
          "instrument_kind": "bond",
          "ytm": "7.21",
          "maturity_date": "2030-05-10",
          "percentage": "6.8"
        },
        {
          "instrument_name": "7.49% NABARD",
          "rating": "AAA",
          "rating_bucket": "aaa_a1plus",
          "instrument_kind": "bond",
          "ytm": "7.12",
          "maturity_date": "2028-10-16",
          "percentage": "5.9"
        },
        {
          "instrument_name": "8.04% Sundaram Finance",
          "rating": "AAA",
          "rating_bucket": "aaa_a1plus",
          "instrument_kind": "ncd",
          "ytm": "7.66",
          "maturity_date": "2029-07-20",
          "percentage": "4.4"
        },
        {
          "instrument_name": "8.65% Aadhar Housing Finance",
          "rating": "AA",
          "rating_bucket": "aa",
          "instrument_kind": "ncd",
          "ytm": "8.42",
          "maturity_date": "2029-03-15",
          "percentage": "3.1"
        }
      ],
      "state_notes": []
    }
  },
  "liquid": {
    "summary": {
      "status": "ready",
      "scope": "combined",
      "held": true,
      "held_by_other_members": [],
      "nav_as_of": "2026-10-31",
      "nav_stale": false,
      "has_history": true,
      "scheme": {
        "id": "028cd66d-5c5e-589c-800d-d83577225fc9",
        "name": "Beacon Liquid Fund",
        "plan": "Direct",
        "category": "Debt Scheme - Liquid Fund",
        "amc_name": "Beacon Mutual Fund"
      },
      "tiles": {
        "current_value": "2250.00",
        "share_of_portfolio_pct": "94.5378",
        "invested": "1600.00",
        "total_gain": "650.00",
        "total_gain_pct": "40.6250",
        "xirr": "0.1234",
        "expense_ratio": {
          "value": "0.70",
          "reference_period": "2026-09-30",
          "plan": "Direct"
        }
      },
      "details": {
        "units": "150.000",
        "average_nav": "10.6667",
        "current_nav": "15.0000",
        "invested": "1600.00",
        "current_value": "2250.00",
        "gain": "650.00",
        "gain_pct": "40.6250",
        "xirr": "0.1234",
        "first_investment": "2025-01-01",
        "last_investment": "2025-06-01",
        "opening_lot": null,
        "folios": [
          {
            "folio_id": "ec34b18e-27b6-5fd0-88e9-d04bf4136f0f",
            "member_id": "80008f0b-4cf4-5e83-b15a-b3122e6abbf2",
            "member_name": "ASHA RAO",
            "folio_masked": "XXXXX9183",
            "folio_number": "4400918/3"
          },
          {
            "folio_id": "e562b2b9-d43a-5957-bee6-8b1eb24de5df",
            "member_id": "c4083fcb-1e9f-50d6-b023-a1a17a1972d1",
            "member_name": "Dev Rao",
            "folio_masked": "XXXXX5678",
            "folio_number": "A12345678"
          }
        ]
      }
    },
    "composition": {
      "status": "ready",
      "scheme_id": "028cd66d-5c5e-589c-800d-d83577225fc9",
      "holdings_as_of": "2026-10-31",
      "age_tag": null,
      "stock_count": 64,
      "top10": [],
      "allocation": {
        "market_cap": [],
        "sector": [],
        "asset_type": []
      },
      "unclassified_pct": "0",
      "kind": "debt",
      "debt_profile": {
        "ytm": "6.42",
        "modified_duration": "0.16",
        "macaulay_duration": "0.17",
        "average_maturity": "0.16",
        "prc_rate_class": 1,
        "prc_credit_class": 1,
        "riskometer": 2,
        "basis": {
          "ytm": "file_footer",
          "modified_duration": "file_footer",
          "macaulay_duration": "file_footer",
          "average_maturity": "file_footer",
          "prc_rate_class": "file_footer",
          "prc_credit_class": "file_footer",
          "riskometer": "file_footer"
        },
        "as_of": {
          "ytm": "2026-10-31",
          "modified_duration": "2026-10-31",
          "macaulay_duration": "2026-10-31",
          "average_maturity": "2026-10-31",
          "prc_rate_class": "2026-10-31",
          "prc_credit_class": "2026-10-31",
          "riskometer": "2026-10-31"
        }
      },
      "allocation_rating": [
        {
          "key": "sovereign",
          "label": "Sovereign",
          "percentage": "18"
        },
        {
          "key": "aaa_a1plus",
          "label": "A1+ / AAA",
          "percentage": "74"
        },
        {
          "key": "cash",
          "label": "Cash & TREPS",
          "percentage": "8"
        }
      ],
      "allocation_instrument": [
        {
          "key": "tbill",
          "label": "T-bills",
          "percentage": "18"
        },
        {
          "key": "cp",
          "label": "Commercial paper",
          "percentage": "44"
        },
        {
          "key": "cd",
          "label": "Certificates of deposit",
          "percentage": "30"
        },
        {
          "key": "cash",
          "label": "Cash & TREPS",
          "percentage": "8"
        }
      ],
      "allocation_maturity": [
        {
          "key": "under_30_days",
          "label": "Under 30 days",
          "percentage": "46"
        },
        {
          "key": "30_to_91_days",
          "label": "30 to 91 days",
          "percentage": "49"
        },
        {
          "key": "over_91_days",
          "label": "Over 91 days",
          "percentage": "0"
        },
        {
          "key": "cash",
          "label": "Cash & TREPS",
          "percentage": "5"
        }
      ],
      "bond_top10": [
        {
          "instrument_name": "91 Day T-Bill",
          "rating": "SOV",
          "rating_bucket": "sovereign",
          "instrument_kind": "tbill",
          "ytm": "5.58",
          "maturity_date": "2026-12-12",
          "percentage": "7.9"
        },
        {
          "instrument_name": "Punjab National Bank CD",
          "rating": "A1+",
          "rating_bucket": "aaa_a1plus",
          "instrument_kind": "cd",
          "ytm": "6.41",
          "maturity_date": "2027-01-04",
          "percentage": "5.1"
        },
        {
          "instrument_name": "Reliance Retail Ventures CP",
          "rating": "A1+",
          "rating_bucket": "aaa_a1plus",
          "instrument_kind": "cp",
          "ytm": "6.55",
          "maturity_date": "2027-01-19",
          "percentage": "4.6"
        },
        {
          "instrument_name": "NABARD CP",
          "rating": "A1+",
          "rating_bucket": "aaa_a1plus",
          "instrument_kind": "cp",
          "ytm": "6.38",
          "maturity_date": "2026-12-29",
          "percentage": "4.2"
        },
        {
          "instrument_name": "HDFC Bank CD",
          "rating": "A1+",
          "rating_bucket": "aaa_a1plus",
          "instrument_kind": "cd",
          "ytm": "6.36",
          "maturity_date": "2027-02-08",
          "percentage": "3.9"
        }
      ],
      "state_notes": []
    }
  },
  "partial": {
    "summary": {
      "status": "ready",
      "scope": "combined",
      "held": true,
      "held_by_other_members": [],
      "nav_as_of": "2026-10-31",
      "nav_stale": false,
      "has_history": true,
      "scheme": {
        "id": "1f7cad92-eb9f-5287-96ae-a41a4b1a9977",
        "name": "Alpha Medium Duration Fund",
        "plan": "Direct",
        "category": "Debt Scheme - Medium Duration Fund",
        "amc_name": "Alpha Mutual Fund"
      },
      "tiles": {
        "current_value": "2250.00",
        "share_of_portfolio_pct": "94.5378",
        "invested": "1600.00",
        "total_gain": "650.00",
        "total_gain_pct": "40.6250",
        "xirr": "0.1234",
        "expense_ratio": {
          "value": "0.70",
          "reference_period": "2026-09-30",
          "plan": "Direct"
        }
      },
      "details": {
        "units": "150.000",
        "average_nav": "10.6667",
        "current_nav": "15.0000",
        "invested": "1600.00",
        "current_value": "2250.00",
        "gain": "650.00",
        "gain_pct": "40.6250",
        "xirr": "0.1234",
        "first_investment": "2025-01-01",
        "last_investment": "2025-06-01",
        "opening_lot": null,
        "folios": [
          {
            "folio_id": "ec34b18e-27b6-5fd0-88e9-d04bf4136f0f",
            "member_id": "80008f0b-4cf4-5e83-b15a-b3122e6abbf2",
            "member_name": "ASHA RAO",
            "folio_masked": "XXXXX9183",
            "folio_number": "4400918/3"
          },
          {
            "folio_id": "e562b2b9-d43a-5957-bee6-8b1eb24de5df",
            "member_id": "c4083fcb-1e9f-50d6-b023-a1a17a1972d1",
            "member_name": "Dev Rao",
            "folio_masked": "XXXXX5678",
            "folio_number": "A12345678"
          }
        ]
      }
    },
    "composition": {
      "status": "ready",
      "scheme_id": "1f7cad92-eb9f-5287-96ae-a41a4b1a9977",
      "holdings_as_of": "2026-09-30",
      "age_tag": null,
      "stock_count": 64,
      "top10": [],
      "allocation": {
        "market_cap": [],
        "sector": [],
        "asset_type": []
      },
      "unclassified_pct": "0",
      "kind": "debt",
      "debt_profile": {
        "ytm": "7.38",
        "modified_duration": "3.10",
        "macaulay_duration": "3.31",
        "average_maturity": "4.20",
        "prc_rate_class": null,
        "prc_credit_class": null,
        "riskometer": 3,
        "basis": {
          "ytm": "computed",
          "modified_duration": "factsheet",
          "macaulay_duration": "factsheet",
          "average_maturity": "factsheet",
          "prc_rate_class": null,
          "prc_credit_class": null,
          "riskometer": "factsheet"
        },
        "as_of": {
          "ytm": "2026-09-30",
          "modified_duration": "2026-10-31",
          "macaulay_duration": "2026-10-31",
          "average_maturity": "2026-10-31",
          "prc_rate_class": null,
          "prc_credit_class": null,
          "riskometer": "2026-10-31"
        }
      },
      "allocation_rating": [
        {
          "key": "sovereign",
          "label": "Sovereign",
          "percentage": "22"
        },
        {
          "key": "aaa_a1plus",
          "label": "AAA & A1+",
          "percentage": "57"
        },
        {
          "key": "aa",
          "label": "AA",
          "percentage": "9"
        },
        {
          "key": "a_and_below",
          "label": "A & below",
          "percentage": "2"
        },
        {
          "key": "unrated",
          "label": "Unrated",
          "percentage": "6"
        },
        {
          "key": "cash",
          "label": "Cash & TREPS",
          "percentage": "4"
        }
      ],
      "allocation_instrument": [
        {
          "key": "gsec",
          "label": "Government securities",
          "percentage": "22"
        },
        {
          "key": "bond",
          "label": "Corporate bonds",
          "percentage": "54"
        },
        {
          "key": "ncd",
          "label": "NCD",
          "percentage": "20"
        },
        {
          "key": "cash",
          "label": "Cash & TREPS",
          "percentage": "4"
        }
      ],
      "allocation_maturity": [
        {
          "key": "under_1",
          "label": "Under 1 year",
          "percentage": "14"
        },
        {
          "key": "1_to_3",
          "label": "1 to 3 years",
          "percentage": "38"
        },
        {
          "key": "3_to_5",
          "label": "3 to 5 years",
          "percentage": "27"
        },
        {
          "key": "5_to_10",
          "label": "5 to 10 years",
          "percentage": "15"
        },
        {
          "key": "over_10",
          "label": "Over 10 years",
          "percentage": "2"
        },
        {
          "key": "cash",
          "label": "Cash & TREPS",
          "percentage": "4"
        }
      ],
      "bond_top10": [
        {
          "instrument_name": "7.18% GOI 2033",
          "rating": "SOV",
          "rating_bucket": "sovereign",
          "instrument_kind": "gsec",
          "ytm": "6.52",
          "maturity_date": "2033-08-14",
          "percentage": "9.4"
        },
        {
          "instrument_name": "7.55% REC Ltd",
          "rating": "AAA",
          "rating_bucket": "aaa_a1plus",
          "instrument_kind": "bond",
          "ytm": "7.21",
          "maturity_date": "2030-05-10",
          "percentage": "6.8"
        },
        {
          "instrument_name": "7.49% NABARD",
          "rating": "AAA",
          "rating_bucket": "aaa_a1plus",
          "instrument_kind": "bond",
          "ytm": "7.12",
          "maturity_date": "2028-10-16",
          "percentage": "5.9"
        },
        {
          "instrument_name": "8.04% Sundaram Finance",
          "rating": "AAA",
          "rating_bucket": "aaa_a1plus",
          "instrument_kind": "ncd",
          "ytm": "7.66",
          "maturity_date": "2029-07-20",
          "percentage": "4.4"
        },
        {
          "instrument_name": "8.65% Aadhar Housing Finance",
          "rating": null,
          "rating_bucket": "unrated",
          "instrument_kind": "ncd",
          "ytm": "8.42",
          "maturity_date": "2029-03-15",
          "percentage": "3.1"
        }
      ],
      "state_notes": [
        {
          "card": "holdings",
          "reason": "file_late",
          "sentence": "October's file from Alpha Mutual Fund is not in yet. Holdings and credit quality are from 30 Sep 2026."
        },
        {
          "card": "debt_profile",
          "reason": "no_footer",
          "sentence": "Duration and yield are from the factsheet"
        },
        {
          "card": "prc",
          "reason": "no_footer",
          "sentence": "Alpha's files do not print the risk-class cell."
        },
        {
          "card": "allocation_rating",
          "reason": "no_rating_in_file",
          "sentence": "These rows have no rating in the file. They are counted as \"Unrated\". 6% of the fund."
        }
      ]
    }
  },
  "noFile": {
    "summary": {
      "status": "ready",
      "scope": "combined",
      "held": true,
      "held_by_other_members": [],
      "nav_as_of": "2026-10-31",
      "nav_stale": false,
      "has_history": true,
      "scheme": {
        "id": "7350910b-c111-5ac3-a3f2-7e11e359032d",
        "name": "Beacon Fixed Maturity Plan",
        "plan": "Direct",
        "category": "Debt Scheme - Fixed Maturity Plans",
        "amc_name": "Beacon Mutual Fund"
      },
      "tiles": {
        "current_value": "2250.00",
        "share_of_portfolio_pct": "94.5378",
        "invested": "1600.00",
        "total_gain": "650.00",
        "total_gain_pct": "40.6250",
        "xirr": "0.1234",
        "expense_ratio": {
          "value": "0.70",
          "reference_period": "2026-09-30",
          "plan": "Direct"
        }
      },
      "details": {
        "units": "150.000",
        "average_nav": "10.6667",
        "current_nav": "15.0000",
        "invested": "1600.00",
        "current_value": "2250.00",
        "gain": "650.00",
        "gain_pct": "40.6250",
        "xirr": "0.1234",
        "first_investment": "2025-01-01",
        "last_investment": "2025-06-01",
        "opening_lot": null,
        "folios": [
          {
            "folio_id": "ec34b18e-27b6-5fd0-88e9-d04bf4136f0f",
            "member_id": "80008f0b-4cf4-5e83-b15a-b3122e6abbf2",
            "member_name": "ASHA RAO",
            "folio_masked": "XXXXX9183",
            "folio_number": "4400918/3"
          },
          {
            "folio_id": "e562b2b9-d43a-5957-bee6-8b1eb24de5df",
            "member_id": "c4083fcb-1e9f-50d6-b023-a1a17a1972d1",
            "member_name": "Dev Rao",
            "folio_masked": "XXXXX5678",
            "folio_number": "A12345678"
          }
        ]
      }
    },
    "composition": {
      "status": "ready",
      "scheme_id": "7350910b-c111-5ac3-a3f2-7e11e359032d",
      "holdings_as_of": "2026-10-31",
      "age_tag": null,
      "stock_count": 0,
      "top10": [],
      "allocation": {
        "market_cap": [],
        "sector": [],
        "asset_type": []
      },
      "unclassified_pct": "16.0000",
      "kind": "debt",
      "debt_profile": null,
      "allocation_rating": [],
      "allocation_instrument": [],
      "allocation_maturity": [],
      "bond_top10": [],
      "state_notes": [
        {
          "card": "composition",
          "reason": "no_file_for_type",
          "sentence": "We don't hold a portfolio file for this kind of fund yet."
        }
      ]
    }
  }
};
