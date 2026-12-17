"""Independent Decimal checks of the synthetic GRE family fixtures.

Run with Python from any directory; no application imports or dependencies.
"""
import json
from datetime import date
from decimal import Decimal, ROUND_HALF_UP, localcontext
from pathlib import Path

D = Decimal
ZERO = D(0)
FIXTURES = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "gre"


def load(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def check(label, actual, expected, tolerance=ZERO):
    print(f"{label}={actual:f}")
    if abs(actual - D(expected)) > tolerance:
        raise ValueError(f"{label}: expected {expected}, tolerance {tolerance}")


def independent_xirr(flows):
    origin = min(day for day, _ in flows)
    dated = [(D((day - origin).days) / D(365), amount)
             for day, amount in flows]

    def npv(rate):
        return sum((amount / (1 + rate) ** years
                    for years, amount in dated), ZERO)

    # These fixtures have outflows followed by a positive terminal valuation.
    low, high = D("-0.99"), D(1)
    low_value = npv(low)
    high_value = npv(high)
    if low_value * high_value >= 0:
        raise ValueError("Family XIRR is not bracketed")
    for _ in range(100):
        middle = (low + high) / 2
        value = npv(middle)
        if abs(value) < D("1e-20"):
            return middle
        if value * low_value > 0:
            low, low_value = middle, value
        else:
            high = middle
    return (low + high) / 2


def payments_due(first, as_of):
    count = (as_of.year - first.year) * 12 + as_of.month - first.month
    return max(0, count + int(as_of.day >= first.day))


def loan_balance(amount, annual_percent, emi, count):
    rate = annual_percent / 1200
    balance = amount
    for _ in range(count):
        balance = balance * (1 + rate) - emi
    return balance


def main():
    with localcontext() as context:
        context.prec = 40
        gold = load("gold_family_x.json")
        estate = load("re_family_x.json")
        expected = gold["expected"]
        price = D(gold["price_per_gram"])
        flows = []
        value = invested = grams = income = ZERO
        for holding in gold["holdings"]:
            quantity = D(holding["quantity"])
            kind = holding["type"]
            if kind in ("physical", "sgb"):
                fine = quantity * D(holding.get("purity_factor", "1"))
                current = fine * price
            elif kind in ("etf", "fund"):
                current = quantity * D(holding["current_unit_price"])
                fine = (quantity * D(holding["grams_per_unit"])
                        if kind == "etf" else current / price)
            else:
                raise ValueError(f"Unknown holding type: {kind}")
            terminal = [f for f in holding["cash_flows"] if f["kind"] == "terminal"]
            if len(terminal) != 1 or terminal[0]["date"] != gold["as_of"]:
                raise ValueError("Expected one terminal flow at the valuation date")
            if abs(current - D(terminal[0]["amount"])) > 1:
                raise ValueError("Terminal flow differs from independently valued holding")
            value += current
            grams += fine
            for flow in holding["cash_flows"]:
                amount = D(flow["amount"])
                flows.append((date.fromisoformat(flow["date"]), amount))
                if flow["kind"] == "purchase":
                    invested -= amount
                elif flow["kind"] == "income":
                    income += amount
        check("gold_family_xirr_percent", independent_xirr(flows) * 100,
              expected["xirr_percent"], D("0.01"))
        check("gold_value", value, expected["value"], D(1))
        check("gold_invested", invested, expected["invested"])
        check("fine_grams", grams.quantize(D("0.01"), rounding=ROUND_HALF_UP),
              expected["fine_grams_display"])
        check("gold_sgb_interest", income, expected["sgb_interest"])

        loan = estate["loan_golden"]
        count = payments_due(date.fromisoformat(loan["first_emi_date"]),
                             date.fromisoformat(loan["as_of"]))
        if count != loan["emis_paid"]:
            raise ValueError("Loan payment dates disagree with the fixture count")
        principal = D(loan["amount"])
        annual_rate = D(loan["annual_rate_percent"])
        rate = annual_rate / 1200
        growth = (1 + rate) ** loan["months"]
        calculated_emi = principal * rate * growth / (growth - 1)
        check("loan_emi", calculated_emi, loan["emi"], D("0.01"))
        check("loan_unrounded", loan_balance(principal, annual_rate, D(loan["emi"]), count),
              loan["expected_balance"], D(1))
        check("loan_rounded", loan_balance(principal, annual_rate, D(loan["rounded_emi"]), count),
              loan["expected_rounded_balance"], D("0.01"))

        rr = estate["ready_reckoner"]
        reference = (D(rr["carpet_sqft"]) / D(rr["sqft_per_sqm"])
                     * D(rr["built_up_factor"]) * D(rr["rate_per_sqm"]))
        check("rr_value", reference, rr["expected_value"], D(1))
        check("rr_difference_percent", (D(rr["current_value"]) / reference - 1) * 100,
              rr["expected_difference_percent"], D("0.01"))

        # Fixed MH metro-cess male example (from 1 Apr 2022): 5% duty + 1% cess = 6%, and 1% registration capped at 30,000.
        stamp = estate["stamp_duty"]
        price = D(stamp["price"])
        prefill = price * D("0.06") + min(price * D("0.01"), D("30000"))
        check("stamp_prefill", prefill, stamp["computed_prefill"])
        override = D(stamp["override"])
        capital_cost = sum((-D(f["amount"]) for f in estate["properties"][0]["capital_flows"]
                            if f["date"] == estate["properties"][0]["purchase_date"]
                            and f["kind"] == "capital_cost"), ZERO)
        check("stamp_override", capital_cost, override)

        value = invested = loans = annual_rent = rented_value = ZERO
        for property_ in estate["properties"]:
            latest = max((v for v in property_["valuations"] if v["date"] <= estate["as_of"]),
                         key=lambda v: v["date"])
            current = D(latest["value"])
            capital = -sum((D(f["amount"]) for f in property_["capital_flows"]), ZERO)
            check(property_["id"] + "_value", current, property_["expected_value"])
            check(property_["id"] + "_invested", capital, property_["expected_invested"])
            value += current
            invested += capital
            # Explicit snapshot balances take precedence over amortization estimates.
            loans += sum((D(item["balance"]) for item in property_["loans"]), ZERO)
            rent = D(property_["monthly_rent"]) * 12
            check(property_["id"] + "_annual_rent", rent, property_["annual_rent"])
            annual_rent += rent
            if rent > 0:
                rented_value += current
        expected = estate["expected"]
        for label, actual, key in (
            ("re_value", value, "value"),
            ("re_invested", invested, "invested"),
            ("re_loans", loans, "loans"),
            ("re_net_value", value - loans, "net_value"),
            ("re_annual_rent", annual_rent, "annual_rent"),
            ("re_rented_value", rented_value, "rented_value"),
        ):
            check(label, actual, expected[key])


if __name__ == "__main__":
    main()
