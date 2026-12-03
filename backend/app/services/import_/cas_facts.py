"""Extract only explicitly supplied CAS facts, without inferring a status."""

import re
from datetime import date

from app.services.import_.facts import FactDraft


def extract_cas_facts(folio: dict, scheme: dict, investor: dict, *, statement_to: date | None) -> list[FactDraft]:
    drafts = []
    for key, fact in (("KYC", "kyc"), ("PANKYC", "pan_kyc")):
        if key in folio:
            value = folio[key]
            if isinstance(value, str) and value.strip():
                drafts.append(FactDraft(fact, value.strip().lower().replace(" ", "_"), "known", None))
            else:
                drafts.append(FactDraft(fact, None, "unknown", "blank_in_statement"))
    if "nominees" in scheme:
        names = [name.strip() for name in scheme["nominees"] or [] if isinstance(name, str) and name.strip()]
        drafts.append(FactDraft("nominee", {"registered": True, "names": names}, "known", None) if names
                      else FactDraft("nominee", None, "unknown", "blank_in_statement"))
    rta = scheme.get("rta")
    if isinstance(rta, str):
        registrar = rta.strip().lower()
        if registrar in ("cams", "kfintech", "kfin"):
            drafts.append(FactDraft("registrar", "kfintech" if registrar == "kfin" else registrar, "known", None))
    advisor = scheme.get("advisor")
    if isinstance(advisor, str) and re.fullmatch(r"(?:ARN-?\d+|INA\d+)", advisor.strip(), re.IGNORECASE):
        drafts.append(FactDraft("arn", advisor.strip().upper(), "known", None))
    # The request email covers every included folio (spec section 3).
    # Header mobile is statement-level; only MF Central supplies folio mobile.
    for fact in ("email",):
        if fact in investor:
            value = investor[fact]
            drafts.append(FactDraft(fact, value.strip(), "known", None) if isinstance(value, str) and value.strip()
                          else FactDraft(fact, None, "unknown", "blank_in_statement"))
    return drafts
