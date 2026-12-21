import pytest

from app.services.contacts.rules import (
    FormatCheck,
    check_registration_id,
    normalise_arn,
    whatsapp_default,
)


@pytest.mark.parametrize("raw", ["arn 112233", "112233", " ARN112233 "])
def test_normalise_arn_forms(raw):
    assert normalise_arn(raw) == "ARN-112233"


def test_ria_ok_and_bad():
    assert check_registration_id("ria", "ina000012345") == FormatCheck("ria", True, "INA000012345")
    assert check_registration_id("ria", "INA12") == FormatCheck("ria", False, "INA12")


def test_ca_has_no_kind():
    assert check_registration_id("ca", " 123456 ") == FormatCheck(None, True, "123456")


@pytest.mark.parametrize(("role", "raw", "kind", "ok", "normalised"), [
    ("mf_distributor", " arn 112233 ", "arn", True, "ARN-112233"),
    ("mf_distributor", "ARN-1234567", "arn", False, "ARN-1234567"),
    ("mf_distributor", "e123456", "euin", True, "E123456"),
    ("mf_distributor", "E12345", "euin", False, "E12345"),
    ("stockbroker", "inz000012345", "broker", True, "INZ000012345"),
    ("stockbroker", "INZ12", "broker", False, "INZ12"),
    ("pms_aif", "inp000012345", "pms", True, "INP000012345"),
    ("pms_aif", "INP12", "pms", False, "INP12"),
    ("pms_aif", "in/aif2/26-27/1234", "aif", True, "IN/AIF2/26-27/1234"),
    ("pms_aif", "IN/AIF2/26-27/123", "aif", False, "IN/AIF2/26-27/123"),
    ("ria", "inr000012345", "rta", True, "INR000012345"),
    ("ria", "INR12", "rta", False, "INR12"),
    ("ria", "", "ria", False, ""),
    ("bank_rm", " branch 12 ", None, True, "BRANCH 12"),
    ("insurance_agent", "agent 12", None, True, "AGENT 12"),
])
def test_registration_patterns(role, raw, kind, ok, normalised):
    assert check_registration_id(role, raw) == FormatCheck(kind, ok, normalised)


@pytest.mark.parametrize(("phone", "expected"), [
    ("+91 98765 43210", "919876543210"),
    ("09876543210", "919876543210"),
    ("9876543210", "919876543210"),
    ("+91 61234 56789", "916123456789"),
    ("5876543210", None),
    ("020 2567 1234", None),
    (None, None),
    ("", None),
    ("+1 9876543210", None),
    ("9876543210 ext 12", None),
])
def test_whatsapp_default(phone, expected):
    assert whatsapp_default(phone) == expected
