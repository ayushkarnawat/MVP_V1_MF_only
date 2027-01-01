"""Gold and property tasks call the pages' functions without their routes, so they ask the routes' two questions here."""
from app.services.assets.flag_gate import enabled_classes
from app.services.auth import session
from app.services.mira.errors import MiraError

CLASSES = {'gold': 'gold', 'property': 'real_estate'}
PAGES = {'gold': '/portfolio/gold', 'property': '/portfolio/real-estate'}


def refusal(db, user, kind: str) -> str | None:
    """Why this account cannot add it now: the class is switched off, or the asset permission is missing."""
    if CLASSES[kind] not in enabled_classes(db, user.id):
        return 'not_found'
    return None if session.asset_consent_given(db, user.id) else 'consent_needed'


def check(ctx, kind: str) -> None:
    reason = refusal(ctx.db, ctx.user, kind)
    if reason:
        raise MiraError(reason, ctx.language)
