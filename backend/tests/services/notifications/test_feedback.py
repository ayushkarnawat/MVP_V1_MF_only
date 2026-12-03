import base64
import json
from datetime import datetime, timedelta, timezone

import httpx
import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.x509.oid import NameOID
from sqlalchemy import select

from app.config import settings
from app.models.notifications import EmailSuppression
from tests.services.notifications.test_outbox import Provider, queue
from tests.services.notifications.test_notifications_service import NOW, accounts

TOPIC = 'arn:aws:sns:ap-south-1:123456789012:feedback-test'
CERT_URL = 'https://sns.ap-south-1.amazonaws.com/test.pem'


@pytest.fixture
def signer(monkeypatch):
    monkeypatch.setattr(settings, 'ses_feedback_topic_arn', TOPIC)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'sns.ap-south-1.amazonaws.com')])
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
            .serial_number(1).not_valid_before(NOW - timedelta(days=1)).not_valid_after(NOW + timedelta(days=365))
            .sign(key, hashes.SHA256()).public_bytes(serialization.Encoding.PEM))

    def signed(*, version='1', type_='Notification', payload=None, **changes):
        message = dict(Type=type_, MessageId='sns-test', Message=json.dumps(payload or {}), Timestamp=NOW.isoformat(),
                       TopicArn=TOPIC, SigningCertURL=CERT_URL, SignatureVersion=version)
        if type_ == 'SubscriptionConfirmation':
            message.update(Token='invented-token', SubscribeURL='https://sns.ap-south-1.amazonaws.com/?Action=ConfirmSubscription')
        message.update(changes)
        fields = (['Message', 'MessageId'] + (['Subject'] if 'Subject' in message else []) + ['Timestamp', 'TopicArn', 'Type']
                  if type_ == 'Notification' else ['Message', 'MessageId', 'SubscribeURL', 'Timestamp', 'Token', 'TopicArn', 'Type'])
        canonical = ''.join(f'{field}\n{message[field]}\n' for field in fields).encode()
        message['Signature'] = base64.b64encode(key.sign(canonical, padding.PKCS1v15(), hashes.SHA256() if version == '2' else hashes.SHA1())).decode()
        return message
    return signed, cert


@pytest.mark.parametrize('version', ['1', '2'])
@pytest.mark.parametrize('subject', [False, True])
def test_valid_signed_notification_is_accepted(signer, version, subject):
    from app.services.notifications.feedback import verify_sns_message
    signed, cert = signer
    verify_sns_message(signed(version=version, **({'Subject': 'Test feedback'} if subject else {})), fetch_cert=lambda url: cert)


@pytest.mark.parametrize('changes', [{'Message': 'tampered'}, {'TopicArn': 'other'}, {'Type': 'UnsubscribeConfirmation'},
    {'SignatureVersion': '3'}, {'Signature': 'bad'}, {'Message': None}])
def test_invalid_envelope_is_rejected(signer, changes):
    from app.services.notifications.feedback import SnsVerificationError, verify_sns_message
    signed, cert = signer
    with pytest.raises(SnsVerificationError):
        verify_sns_message({**signed(), **changes}, fetch_cert=lambda url: cert)


def test_empty_topic_setting_rejects_all(signer, monkeypatch):
    from app.services.notifications.feedback import SnsVerificationError, verify_sns_message
    signed, cert = signer
    monkeypatch.setattr(settings, 'ses_feedback_topic_arn', '')
    with pytest.raises(SnsVerificationError):
        verify_sns_message(signed(), fetch_cert=lambda url: pytest.fail('must reject before fetching'))


@pytest.mark.parametrize('url', ['http://sns.ap-south-1.amazonaws.com/c.pem', 'https://evil.example/c.pem',
    'https://sns.ap-south-1.amazonaws.com.evil.example/c.pem', 'https://sns.ap-south-1.amazonaws.com/c.txt',
    'https://user@sns.ap-south-1.amazonaws.com/c.pem', 'https://sns.ap-south-1.amazonaws.com:444/c.pem'])
def test_signing_cert_url_must_be_sns_https_pem(signer, url):
    from app.services.notifications.feedback import SnsVerificationError, verify_sns_message
    signed, _ = signer
    with pytest.raises(SnsVerificationError):
        verify_sns_message(signed(SigningCertURL=url), fetch_cert=lambda url: pytest.fail('unsafe fetch'))


def test_subscription_confirmation_only_follows_an_sns_host(signer, monkeypatch):
    from app.services.notifications import feedback
    signed, cert = signer
    calls = []
    def fetch(url):
        calls.append(url)
        return cert if url == CERT_URL else b'confirmed'
    monkeypatch.setattr(feedback, '_fetch', fetch)
    feedback.verify_sns_message(signed(type_='SubscriptionConfirmation'))
    assert len(calls) == 2
    calls.clear()
    with pytest.raises(feedback.SnsVerificationError):
        feedback.verify_sns_message(signed(type_='SubscriptionConfirmation', SubscribeURL='https://evil.example/'))
    assert calls == []


@pytest.mark.parametrize('field', ['SigningCertURL', 'SubscribeURL'])
@pytest.mark.parametrize('host', ['sns.s3.amazonaws.com', 'sns.us-east-1.amazonaws.com',
                                'sns.ap-south-1.amazonaws.com.cn'])
def test_sns_urls_must_match_configured_topic_region(signer, monkeypatch, field, host):
    from app.services.notifications import feedback
    signed, _ = signer
    monkeypatch.setattr(feedback, '_fetch', lambda url: pytest.fail('unsafe fetch'))
    message = signed(type_='SubscriptionConfirmation', **{field: f'https://{host}/test.pem'})
    with pytest.raises(feedback.SnsVerificationError):
        feedback.verify_sns_message(message)


@pytest.mark.parametrize('region', ['cn-north-1', 'cn-northwest-1'])
@pytest.mark.parametrize('suffix,accepted', [('amazonaws.com.cn', True), ('amazonaws.com', False)])
def test_china_topic_requires_china_sns_domain(signer, monkeypatch, region, suffix, accepted):
    from app.services.notifications import feedback
    signed, cert = signer
    topic = f'arn:aws-cn:sns:{region}:123456789012:feedback-test'
    monkeypatch.setattr(settings, 'ses_feedback_topic_arn', topic)
    calls = []
    monkeypatch.setattr(feedback, '_fetch', lambda url: calls.append(url) or cert)
    message = signed(type_='SubscriptionConfirmation', TopicArn=topic,
                     SigningCertURL=f'https://sns.{region}.{suffix}/test.pem',
                     SubscribeURL=f'https://sns.{region}.{suffix}/?Action=ConfirmSubscription')
    if accepted:
        feedback.verify_sns_message(message)
        assert calls == [message['SigningCertURL'], message['SubscribeURL']]
    else:
        with pytest.raises(feedback.SnsVerificationError):
            feedback.verify_sns_message(message)
        assert calls == []


def payload(event, *, provider='message-1', permanent=True):
    section = {'Delivery': 'delivery', 'Bounce': 'bounce', 'Complaint': 'complaint'}[event]
    details = {'timestamp': NOW.isoformat()}
    if event == 'Bounce':
        details.update(bounceType='Permanent' if permanent else 'Transient', bouncedRecipients=[{'emailAddress': 'head@example.test'}])
    if event == 'Complaint':
        details['complainedRecipients'] = [{'emailAddress': 'head@example.test'}]
    return {'notificationType': event, 'mail': {'messageId': provider}, section: details}


@pytest.mark.parametrize('event,status,reason', [('Bounce', 'bounced', 'hard_bounce'), ('Complaint', 'complaint', 'complaint'), ('Delivery', 'delivered', None)])
def test_feedback_updates_delivery_and_suppresses_only_failures(db_session, queue, event, status, reason):
    from app.services.notifications.feedback import apply_feedback
    from app.services.notifications.outbox import address_hash, run_outbox
    row = queue()
    provider = Provider()
    run_outbox(db_session, now=NOW, provider=provider)
    for _ in range(2):
        events = apply_feedback(db_session, payload(event), now=NOW)
        db_session.commit()
    assert row.status == status
    assert len(events) == 1 and events[0].at == NOW and events[0].at.tzinfo is timezone.utc
    rows = db_session.scalars(select(EmailSuppression)).all()
    if reason:
        assert len(rows) == 1 and rows[0].reason == reason and rows[0].address_hash == address_hash('head@example.test')
        assert 'head@example.test' not in rows[0].address_masked
        queue(key='after-feedback')
        assert run_outbox(db_session, now=NOW, provider=provider).suppressed == 1
        assert len(provider.sent) == 1
        queue(kind='security_account', key='required')
        assert run_outbox(db_session, now=NOW, provider=provider).sent == 1
    else:
        assert rows == []


def test_transient_bounce_does_not_suppress(db_session, queue):
    from app.services.notifications.feedback import apply_feedback
    row = queue()
    row.provider_id = 'message-1'
    db_session.flush()
    events = apply_feedback(db_session, payload('Bounce', permanent=False), now=NOW)
    assert len(events) == 1 and not events[0].permanent
    assert row.status == 'pending' and db_session.scalars(select(EmailSuppression)).all() == []


def test_unknown_message_and_event_are_ignored(db_session, caplog):
    from app.services.notifications.feedback import apply_feedback
    assert apply_feedback(db_session, payload('Bounce'), now=NOW) == []
    assert apply_feedback(db_session, {'notificationType': 'Open'}, now=NOW) == []
    assert caplog.text.count('SES_FEEDBACK_IGNORED') == 2


def test_network_fetch_has_hook_and_never_follows_redirects(monkeypatch):
    from app.services.notifications import feedback
    calls = []
    async def handler(request):
        calls.append(str(request.url))
        return httpx.Response(302, headers={'location': 'https://evil.example/'})
    real_client = httpx.AsyncClient
    def client(**kwargs):
        assert kwargs['follow_redirects'] is False and kwargs['event_hooks']['response']
        return real_client(**kwargs, transport=httpx.MockTransport(handler))
    monkeypatch.setattr(feedback.httpx, 'AsyncClient', client)
    with pytest.raises(httpx.HTTPStatusError):
        feedback._fetch(CERT_URL)
    assert calls == [CERT_URL]
