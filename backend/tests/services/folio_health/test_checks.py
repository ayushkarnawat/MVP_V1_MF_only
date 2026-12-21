from app.services.folio_health.checks import contact_outliers
from app.services.import_ import facts
from tests.services.folio_health.test_missing import holding, NOW, SEEN
from tests.services.import_.source_layer.builders import make_member


def test_email_differs_by_hash_only(db_session, monkeypatch):
    member = make_member(db_session)
    member.email = 'rahul@example.com'
    a, _ = holding(db_session, member)
    from app.models.folio import Folio
    b = Folio(household_member_id=member.id, scheme_id=a.scheme_id, folio_number='9999')
    db_session.add(b)
    db_session.flush()
    for f, email in [(a, member.email), (b, 'other@example.com')]:
        facts.write_fact(db_session, folio_id=f.id, fact='email', value=email, state='known',
                         reason=None, source='cas_cams', as_of=SEEN, import_id=None)
    monkeypatch.setattr(facts, 'decrypt_bytes', lambda *_: (_ for _ in ()).throw(AssertionError('decrypt')))
    hashes = facts.read_fact_hashes(db_session, [a.id, b.id])
    assert contact_outliers([a, b], {member.id: member}, hashes) == {b.id}
