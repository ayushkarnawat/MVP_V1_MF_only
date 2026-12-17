"""The real India Post file has two quirks the first loader refused: a state name with a leading
'THE', and offices with state and district both 'NA'. Never guess either one."""
import gzip
from pathlib import Path

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.models.real_estate_ref import PinDirectory
from scripts.jobs.refresh_pin_directory_monthly import load_csv

HEAD = "circlename,regionname,divisionname,officename,pincode,officetype,delivery,district,statename,latitude,longitude\n"
ROWS = (
    "Gujarat Circle,R,D,Silvassa HO,396230,HO,Delivery,DADRA AND NAGAR HAVELI,THE DADRA AND NAGAR HAVELI AND DAMAN AND DIU,20.27,73.01\n"
    "Andhra Pradesh Circle,R,D,Kolalapudi B.O,523261,BO,Delivery,NA,NA,15.88,80.10\n"
    "Maharashtra Circle,R,D,Mumbai GPO,400001,HO,Delivery,MUMBAI,MAHARASHTRA,18.93,72.83\n"
)


def _db():
    engine = create_engine("sqlite://")
    PinDirectory.__table__.create(engine)
    return Session(engine)


def test_the_prefix_state_maps_and_na_offices_are_left_out(tmp_path: Path):
    path = tmp_path / "pins.csv.gz"
    path.write_bytes(gzip.compress((HEAD + ROWS).encode("utf-8")))
    skipped: list[tuple[str, str]] = []
    with _db() as db:
        assert load_csv(db, path, skipped=skipped) == 2
        assert skipped == [("523261", "Kolalapudi B.O")]
        assert db.scalar(select(PinDirectory.state_code).where(PinDirectory.pin == "396230")) == "DN"
        assert db.scalar(select(func.count()).select_from(PinDirectory).where(PinDirectory.pin == "523261")) == 0


def test_an_unknown_real_state_still_stops_the_load(tmp_path: Path):
    path = tmp_path / "pins.csv"
    path.write_text(HEAD + "C,R,D,Odd SO,111111,PO,Delivery,X,ATLANTIS,1,1\n", encoding="utf-8")
    with _db() as db:
        try:
            load_csv(db, path)
        except ValueError:
            return
    raise AssertionError("an unknown state must not be loaded")


def test_an_impossible_coordinate_is_stored_empty_not_guessed(tmp_path: Path):
    path = tmp_path / "pins.csv"
    path.write_text(HEAD + "C,R,D,Udari BO,497101,BO,Delivery,KORIYA,CHHATTISGARH,23724.29,832015.52\n", encoding="utf-8")
    bad: list[tuple[str, str]] = []
    with _db() as db:
        assert load_csv(db, path, bad_coordinates=bad) == 1
        row = db.scalars(select(PinDirectory)).one()
        assert row.lat is None and row.lng is None and len(bad) == 2
