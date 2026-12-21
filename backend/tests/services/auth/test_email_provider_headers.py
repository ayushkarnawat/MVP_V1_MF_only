import boto3
from botocore.stub import Stubber

from app.config import settings
from app.services.auth import email_provider as module
from app.services.auth.email_provider import SesEmailProvider, StubEmailProvider


def test_provider_sends_list_unsubscribe_headers_through_sesv2(monkeypatch):
    client = boto3.client("sesv2", region_name="ap-south-1", aws_access_key_id="testing", aws_secret_access_key="testing")
    monkeypatch.setattr(settings, "aws_region", "ap-south-1")
    monkeypatch.setattr(settings, "ses_from_email", "sender@example.test")
    monkeypatch.setattr(module.boto3, "client", lambda service, **kwargs: client if service == "sesv2" else (_ for _ in ()).throw(AssertionError(service)))
    headers = {"List-Unsubscribe": "<https://app.example.test/u/test>", "List-Unsubscribe-Post": "List-Unsubscribe=One-Click"}
    params = {"FromEmailAddress": "sender@example.test", "Destination": {"ToAddresses": ["head@example.test"]}, "Content": {"Simple": {
        "Subject": {"Data": "Subject", "Charset": "UTF-8"},
        "Body": {"Text": {"Data": "Text", "Charset": "UTF-8"}, "Html": {"Data": "<p>Text</p>", "Charset": "UTF-8"}},
        "Headers": [{"Name": key, "Value": value} for key, value in headers.items()],
    }}}
    with Stubber(client) as stub:
        stub.add_response("send_email", {"MessageId": "test-message-id"}, params)
        assert SesEmailProvider().send_with_headers("head@example.test", "Subject", "Text", "<p>Text</p>", headers=headers) == "test-message-id"
        stub.assert_no_pending_responses()


def test_stub_provider_returns_an_id_and_sends_nothing(caplog):
    provider = StubEmailProvider()
    with caplog.at_level("INFO"):
        first = provider.send_with_headers("head@example.test", "Private subject", "Private body", headers={})
        second = provider.send_with_headers("head@example.test", "Private subject", "Private body")
    assert first.startswith("stub-") and second.startswith("stub-") and first != second
    assert "head@example.test" not in caplog.text and "Private" not in caplog.text


def test_send_email_old_signature_is_unchanged(monkeypatch):
    client = boto3.client("ses", region_name="ap-south-1", aws_access_key_id="testing", aws_secret_access_key="testing")
    monkeypatch.setattr(settings, "aws_region", "ap-south-1")
    monkeypatch.setattr(settings, "ses_from_email", "sender@example.test")
    monkeypatch.setattr(module.boto3, "client", lambda service, **kwargs: client if service == "ses" else (_ for _ in ()).throw(AssertionError(service)))
    params = {"Source": "sender@example.test", "Destination": {"ToAddresses": ["head@example.test"]}, "Message": {
        "Subject": {"Data": "Subject", "Charset": "UTF-8"}, "Body": {"Text": {"Data": "Text", "Charset": "UTF-8"}},
    }}
    with Stubber(client) as stub:
        stub.add_response("send_email", {"MessageId": "old-message"}, params)
        assert SesEmailProvider().send_email("head@example.test", "Subject", "Text") is None
        stub.assert_no_pending_responses()
