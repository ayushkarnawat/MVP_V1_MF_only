"""Verified SNS envelopes and SES delivery feedback. Callers own the transaction."""

import asyncio
import base64
import logging
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Literal
from urllib.parse import urlsplit

import httpx
from cryptography import x509
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models.notifications import EmailSuppression, NotificationDelivery
from app.services.notifications.outbox import address_hash
from app.services.notifications.rules import _utc
from app.services.source_watch.hooks import client_hooks

logger = logging.getLogger(__name__)


class SnsVerificationError(ValueError):
    pass


@dataclass(frozen=True)
class FeedbackEvent:
    provider_id: str
    kind: Literal['delivered', 'bounce', 'complaint']
    at: datetime
    permanent: bool


def _sns_url(value: Any, *, certificate: bool = False) -> str:
    if not isinstance(value, str) or any(char.isspace() for char in value) or '\\' in value:
        raise SnsVerificationError('Invalid SNS URL')
    try:
        topic = settings.ses_feedback_topic_arn.split(':')
        if (len(topic) != 6 or topic[0] != 'arn' or topic[2] != 'sns'
                or not re.fullmatch(r'[a-z]{2}(?:-[a-z]+)+-[0-9]+', topic[3])):
            raise SnsVerificationError('Invalid SNS topic ARN')
        region = topic[3]
        suffix = 'amazonaws.com.cn' if region.startswith('cn-') else 'amazonaws.com'
        url = urlsplit(value)
        valid = (url.scheme == 'https' and url.hostname == f'sns.{region}.{suffix}'
                 and not url.username and not url.password and url.port in (None, 443)
                 and not url.fragment)
        if not valid or (certificate and (not url.path.endswith('.pem') or url.query)):
            raise SnsVerificationError('Invalid SNS URL')
    except ValueError as exc:
        raise SnsVerificationError('Invalid SNS URL') from exc
    return value


def _fetch(url: str) -> bytes:
    async def run() -> bytes:
        async with httpx.AsyncClient(timeout=10, follow_redirects=False, event_hooks=client_hooks("sns_signing_cert")) as client:
            response = await client.get(url)
            response.raise_for_status()
            return response.content
    return asyncio.run(run())


def verify_sns_message(message: Mapping[str, Any], *, fetch_cert: Callable[[str], bytes] | None = None) -> None:
    if (not settings.ses_feedback_topic_arn or message.get('TopicArn') != settings.ses_feedback_topic_arn
            or message.get('Type') not in ('Notification', 'SubscriptionConfirmation')):
        raise SnsVerificationError('Unexpected SNS topic or type')
    if message['Type'] == 'Notification':
        fields = ['Message', 'MessageId'] + (['Subject'] if 'Subject' in message else []) + ['Timestamp', 'TopicArn', 'Type']
    else:
        fields = ['Message', 'MessageId', 'SubscribeURL', 'Timestamp', 'Token', 'TopicArn', 'Type']
    if any(not isinstance(message.get(field), str) for field in fields):
        raise SnsVerificationError('Missing SNS fields')
    version = message.get('SignatureVersion')
    if version not in ('1', '2'):
        raise SnsVerificationError('Unsupported SNS signature version')
    cert_url = _sns_url(message.get('SigningCertURL'), certificate=True)
    confirm_url = _sns_url(message.get('SubscribeURL')) if message['Type'] == 'SubscriptionConfirmation' else None
    try:
        signature = base64.b64decode(message['Signature'], validate=True)
        canonical = ''.join(f'{field}\n{message[field]}\n' for field in fields).encode('utf-8')
        cert = x509.load_pem_x509_certificate((fetch_cert or _fetch)(cert_url))
        key = cert.public_key()
        if not isinstance(key, rsa.RSAPublicKey):
            raise SnsVerificationError('SNS certificate must contain an RSA key')
        key.verify(signature, canonical, padding.PKCS1v15(), hashes.SHA1() if version == '1' else hashes.SHA256())
    except (ValueError, TypeError, KeyError, InvalidSignature) as exc:
        raise SnsVerificationError('Invalid SNS signature') from exc
    # This URL is signed and checked before making any confirmation request.
    if confirm_url:
        _fetch(confirm_url)


def apply_feedback(db: Session, message: Mapping[str, Any], *, now: datetime | None = None) -> list[FeedbackEvent]:
    now = _utc(now or datetime.now(timezone.utc))
    event_type = message.get('notificationType', message.get('eventType'))
    definitions = {'Delivery': ('delivery', 'delivered', 'delivered'), 'Bounce': ('bounce', 'bounce', 'bounced'),
                   'Complaint': ('complaint', 'complaint', 'complaint')}
    if event_type not in definitions:
        logger.warning('SES_FEEDBACK_IGNORED reason=unknown_event')
        return []
    mail = message.get('mail')
    provider_id = mail.get('messageId') if isinstance(mail, Mapping) else None
    deliveries = db.scalars(select(NotificationDelivery).where(
        NotificationDelivery.provider_id == provider_id, NotificationDelivery.channel == 'email',
    )).all() if isinstance(provider_id, str) and provider_id else []
    if not deliveries:
        logger.warning('SES_FEEDBACK_IGNORED reason=unknown_message')
        return []
    section, kind, status = definitions[event_type]
    details = message.get(section)
    if not isinstance(details, Mapping):
        logger.warning('SES_FEEDBACK_IGNORED reason=malformed_event')
        return []
    try:
        at = _utc(datetime.fromisoformat(details['timestamp'])) if details.get('timestamp') else now
    except (ValueError, TypeError):
        logger.warning('SES_FEEDBACK_IGNORED reason=invalid_timestamp')
        return []
    permanent = event_type == 'Complaint' or (event_type == 'Bounce' and details.get('bounceType') == 'Permanent')
    if event_type != 'Bounce' or permanent:
        for delivery in deliveries:
            delivery.status = status
    if permanent:
        recipients = details.get('bouncedRecipients' if event_type == 'Bounce' else 'complainedRecipients', [])
        for recipient in recipients if isinstance(recipients, list) else []:
            address = recipient.get('emailAddress') if isinstance(recipient, Mapping) else None
            if not isinstance(address, str) or '@' not in address:
                continue
            hashed = address_hash(address)
            if db.scalar(select(EmailSuppression.id).where(EmailSuppression.address_hash == hashed)) is None:
                local, domain = address.strip().lower().split('@', 1)
                db.add(EmailSuppression(address_hash=hashed, address_masked=f'{local[:1]}***@{domain[:1]}***',
                       reason='hard_bounce' if event_type == 'Bounce' else 'complaint', first_seen_at=now,
                       source_provider_id=provider_id))
                db.flush()
    return [FeedbackEvent(provider_id=provider_id, kind=kind, at=at, permanent=permanent)]
