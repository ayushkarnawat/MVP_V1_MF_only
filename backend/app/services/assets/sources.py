"""Public provenance and refresh cadence for asset estimates."""
from pydantic import BaseModel


class DataSourceOut(BaseModel):
    key: str
    name: str
    used_for: str
    update_cadence: str
    attribution: str | None = None


def data_sources() -> list[DataSourceOut]:
    return [
        DataSourceOut(key="amfi", name="AMFI", used_for="Mutual fund NAVs used in gold estimates",
                      update_cadence="Daily"),
        DataSourceOut(key="rbi", name="RBI", used_for="Sovereign Gold Bond notices and gold price anchors",
                      update_cadence="Weekly notice checks"),
        DataSourceOut(key="nhb", name="NHB RESIDEX", used_for="City house price indices",
                      update_cadence="Quarterly"),
        DataSourceOut(key="india_post", name="India Post", used_for="PIN directory",
                      update_cadence="Monthly",
                      attribution="Source: Department of Posts, Government of India, via data.gov.in. Licensed under the Government Open Data License - India (GODL-India)."),
        DataSourceOut(key="maharashtra", name="Maharashtra", used_for="Ready Reckoner reference rates",
                      update_cadence="User-entered rate from the official lookup"),
        DataSourceOut(key="delhi", name="Delhi", used_for="Circle rate reference table",
                      update_cadence="Annual review of the manually entered table"),
    ]
