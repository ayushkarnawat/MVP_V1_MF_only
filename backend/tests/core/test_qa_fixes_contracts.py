import json
from pathlib import Path

import pytest

from app.schemas.qa_fixes import (ContractAScoreCard, ContractBWealth, ContractCContacts, ContractDGoldStamp)

FIX = Path(__file__).resolve().parents[3] / "Docs" / "orchestration" / "qa-fixes-fixtures"


def load(name):
    return json.loads((FIX / name).read_text(encoding="utf-8"))


def test_contract_a_fixtures_validate():
    assert ContractAScoreCard(**load("contract-a-score-card.json")).plan == "direct"
    assert ContractAScoreCard(**load("contract-a-not-scored-index.json")).not_scored_reason == "index"


def test_contract_b_totals_add_up():
    w = ContractBWealth(**load("contract-b-wealth.json"))
    assert w.total_rupees == sum(c.value_rupees for c in w.classes) == 28959272


def test_contract_c_validates():
    assert [g.key for g in ContractCContacts(**load("contract-c-contacts.json")).groups] == ["distributors", "houses", "regulators"]


def test_contract_d_validates():
    d = ContractDGoldStamp(**load("contract-d-gold-stamp.json"))
    assert d.same_money.direction == "down" and d.stamp_duty.status == "ok"


def test_rejects_bad_plan():
    bad = load("contract-a-score-card.json")
    bad["plan"] = "DIRECT"
    with pytest.raises(Exception):
        ContractAScoreCard(**bad)
