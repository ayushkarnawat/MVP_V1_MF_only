"""A change of the head of the family, for Mira. It follows the Vault's rule (owner, 14 Dec 2026): the new head agrees again.

- Every Mira permission that is given is withdrawn, so nothing of the old head's chats or memories can be read.
- Nothing is deleted yet, because the old head has 24 hours to undo the change.
- When the new head says yes to Mira, the old head's chats and memories are deleted first (``forget_before_consent``).
- After an undo the old head finds their own chats again. What the other head began in between goes when they agree.
"""
from app.models.enums import ConsentAction, ConsentPurpose
from app.services.legal.consent import latest_state, record_consent
from app.services.legal.registry import LegalDocument

SURFACE, UNDO_SURFACE = 'head_change', 'head_change_undo'
PURPOSES = tuple(ConsentPurpose(key) for key in ('mira', 'mira_journal', 'mira_vault', 'mira_voice', 'mira_pictures', 'mira_training'))


def _withdraw(db, user_id, rows, surface, evidence, now):
    # Names the exact text that was agreed to, as the Vault does.
    documents = [LegalDocument(row.document_type, row.document_version, '', (row.purpose_code,), '', row.document_sha256) for row in rows]
    record_consent(db, user_id=user_id, documents=documents, action=ConsentAction.WITHDRAWN, surface=surface,
                   evidence=evidence, recorded_at=now)


def on_head_change(db, *, user_id, evidence, now) -> None:
    """Inside the swap's transaction. Never commits."""
    state = latest_state(db, user_id)
    rows = [state[p] for p in PURPOSES if p in state and state[p].action == ConsentAction.GIVEN]
    if rows:
        _withdraw(db, user_id, rows, SURFACE, evidence, now)
        db.flush()


def on_undo(db, *, user_id, evidence, now) -> None:
    """Inside the undo's transaction. Never commits."""
    if on_hold(db, user_id):
        _withdraw(db, user_id, [latest_state(db, user_id)[ConsentPurpose('mira')]], UNDO_SURFACE, evidence, now)
        db.flush()
    else:
        on_head_change(db, user_id=user_id, evidence=evidence, now=now)


def on_hold(db, user_id) -> bool:
    """The saved chats belong to the other head, and the one who signs in now has not agreed yet."""
    row = latest_state(db, user_id).get(ConsentPurpose('mira'))
    return row is not None and row.action == ConsentAction.WITHDRAWN and row.surface == SURFACE
