import csv
from decimal import Decimal

from sqlalchemy import func, select

from app.models.real_estate_ref import PinDirectory
from app.services.places.pin import lookup
from scripts.jobs.refresh_pin_directory_monthly import load_csv


def synthetic_csv(tmp_path):
    path = tmp_path / "india_post_synthetic.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["pincode", "officename", "officetype", "district", "statename", "latitude", "longitude"])
        writer.writeheader()
        for i in range(1000):
            writer.writerow(dict(pincode="411001", officename=f"Synthetic office {i:04}", officetype="S.O", district="Pune", statename="MAHARASHTRA", latitude="18.52", longitude="73.85"))
    return path


def test_loader_about_160000_rows_idempotent(db_session, tmp_path):
    path = synthetic_csv(tmp_path)
    assert load_csv(db_session, path) == 1000
    assert load_csv(db_session, path) == 1000
    assert db_session.scalar(select(func.count()).select_from(PinDirectory)) == 1000
    assert db_session.get(PinDirectory, ("411001", "Synthetic office 0000")).lat == Decimal("18.52")


def test_pin_lookup_returns_localities_district_state_index_city(db_session, tmp_path):
    load_csv(db_session, synthetic_csv(tmp_path))
    result = lookup(db_session, "411001")
    assert result.district == "Pune"
    assert result.state_code == "MH"
    assert result.index_geo_code == "Pune"
    assert len(result.offices) == 1000
    assert result.offices[0].office_name == "Synthetic office 0000"
    assert result.offices[0].office_type == "S.O"
    assert "GODL-India" in result.sources[0].attribution


def test_unknown_pin_returns_none(db_session):
    assert lookup(db_session, "999999") is None


def test_loader_updates_existing_office_and_unmapped_city(db_session, tmp_path):
    path = synthetic_csv(tmp_path)
    load_csv(db_session, path)
    content = path.read_text().replace("Pune", "Synthetic District")
    path.write_text(content)
    load_csv(db_session, path)
    row = db_session.get(PinDirectory, ("411001", "Synthetic office 0000"))
    assert row.district == "Synthetic District"
    assert row.index_geo_code is None
    assert db_session.scalar(select(func.count()).select_from(PinDirectory)) == 1000


def test_loader_validates_whole_file_before_writing(db_session, tmp_path):
    import pytest
    path = synthetic_csv(tmp_path)
    with path.open("a") as handle:
        handle.write("bad,Invalid,S.O,Pune,MAHARASHTRA,18.52,73.85\n")
    with pytest.raises(ValueError, match="PIN"):
        load_csv(db_session, path)
    assert db_session.scalar(select(func.count()).select_from(PinDirectory)) == 0
