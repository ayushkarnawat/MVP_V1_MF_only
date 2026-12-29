import re
from pathlib import Path

import pytest
from pydantic import BaseModel, ValidationError

from app.services.mira import schemas


def ts_names(path):
    return set(re.findall(r"export (?:type|interface) (\w+)", Path(path).read_text(encoding="utf-8")))


def test_contract_matches_types_file():
    path = Path(__file__).resolve().parents[4] / "frontend/src/features/mira/types.ts"
    if not path.exists():
        pytest.skip("Frontend types have not landed")
    assert ts_names(path) <= set(vars(schemas))


def test_contract_forbids_unknown_fields_and_input_identity():
    for model in vars(schemas).values():
        if isinstance(model, type) and issubclass(model, BaseModel) and model is not BaseModel:
            assert model.model_config["extra"] == "forbid", model.__name__
            assert not {"user_id", "account_id"} & model.model_fields.keys()
    with pytest.raises(ValidationError):
        schemas.TurnIn(text="A question", page={"route": "/home", "member_id": None}, language="en", source="typed", user_id="forged")


def test_blocks_and_actions_are_discriminated_and_money_stays_text():
    row = schemas.Row(label="Value", value="9007199254740993.12")
    assert row.model_dump()["value"] == "9007199254740993.12"
    with pytest.raises(ValidationError):
        schemas.Row(label="Value", bar=101)
    with pytest.raises(ValidationError):
        schemas.Next(label="Open", do={"kind": "open", "href": "/home", "act": "confirm"})
    with pytest.raises(ValidationError):
        schemas.TurnIn(text="x" * 501, page={"route": "/home", "member_id": None}, language="en", source="typed")


def test_turn_sliders_are_bounded_text():
    payload = dict(text='Change the term', page={'route': '/home', 'member_id': None}, language='en', source='typed')
    assert schemas.TurnIn(**payload, sliders={'term': '12'}).sliders == {'term': '12'}
    for sliders in ({str(i): '1' for i in range(6)}, {'term': 'x' * 41}, {'term': 12}):
        with pytest.raises(ValidationError):
            schemas.TurnIn(**payload, sliders=sliders)


def test_lives_columns_keep_the_from_wire_name():
    column = schemas.LifeColumn.model_validate({'from': '2027-01', 'to': '2027-02', 'ok': True, 'life_ids': [1]})
    assert column.model_dump(mode='json') == {'from': '2027-01', 'to': '2027-02', 'ok': True, 'life_ids': [1]}
