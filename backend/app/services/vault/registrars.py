from collections.abc import Mapping
from typing import Literal

from app.models.folio import Folio
from app.services.import_.facts import FolioFactView

Registrar = Literal["cams", "kfintech"]
REGISTRAR_PAGES = {
    "cams": "https://www.camsonline.com/Investors/Statements/Single-Folio-Account-Statement",
    "kfintech": "https://mfs.kfintech.com/investor/General/AccountStatement",
}
REGISTRAR_LIMITATIONS = {"cams": "CAMS limits this statement to the last five transactions.", "kfintech": None}


def normalize(value: object) -> Registrar | None:
    text = str(value).strip().lower()
    return "cams" if text == "cams" else "kfintech" if text in ("kfintech", "kfin", "karvy") else None


def registrar_for(folio: Folio, facts: Mapping[str, FolioFactView], amc_map: Mapping[str, str],
                  *, amc_name: str | None = None) -> Registrar | None:
    fact = facts.get("registrar")
    if fact is not None and fact.state == "known":
        registrar = normalize(fact.value)
        if registrar:
            return registrar
    # Folio has no ORM relationship to Scheme; callers with database rows pass its name.
    if amc_name is None:
        amc_name = getattr(getattr(folio, "scheme", None), "amc_name", None)
    return normalize(amc_map.get(amc_name)) if amc_name else None
