import re
from dataclasses import dataclass
from typing import Literal

Role = Literal["mf_distributor", "ria", "ca", "insurance_agent", "bank_rm", "stockbroker", "pms_aif"]
RegKind = Literal["arn", "euin", "ria", "broker", "pms", "aif", "rta"]


@dataclass(frozen=True)
class FormatCheck:
    kind: RegKind | None
    ok: bool
    normalised: str


_PATTERNS: dict[RegKind, str] = {
    "arn": r"ARN-\d{1,6}",
    "euin": r"E\d{6}",
    "ria": r"INA\d{9}",
    "broker": r"INZ\d{9}",
    "pms": r"INP\d{9}",
    "aif": r"IN/AIF\d/\d{2}-\d{2}/\d{4,}",
    "rta": r"INR\d{9}",
}
_ROLE_KINDS: dict[Role, RegKind] = {
    "mf_distributor": "arn", "ria": "ria", "stockbroker": "broker", "pms_aif": "pms",
}
_PREFIX_KINDS: tuple[tuple[str, RegKind], ...] = (
    ("ARN", "arn"), ("E", "euin"), ("INA", "ria"), ("INZ", "broker"),
    ("INP", "pms"), ("IN/AIF", "aif"), ("INR", "rta"),
)


def normalise_arn(raw: str) -> str:
    normalised = raw.strip().upper()
    match = re.fullmatch(r"(?:ARN[\s-]*)?(\d+)", normalised)
    return f"ARN-{match[1]}" if match else normalised


def check_registration_id(role: Role, raw: str) -> FormatCheck:
    normalised = raw.strip().upper()
    kind = _ROLE_KINDS.get(role)
    if kind is None:
        return FormatCheck(None, True, normalised)
    kind = next((value for prefix, value in _PREFIX_KINDS if normalised.startswith(prefix)), kind)
    if kind == "arn":
        normalised = normalise_arn(normalised)
    return FormatCheck(kind, re.fullmatch(_PATTERNS[kind], normalised) is not None, normalised)


def whatsapp_default(phone: str | None) -> str | None:
    if phone is None:
        return None
    compact = re.sub(r"[\s().-]", "", phone)
    match = re.fullmatch(r"(?:\+91|91|0)?([6-9][0-9]{9})", compact)
    return f"91{match[1]}" if match else None
