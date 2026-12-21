from app.services.folio_health.view import health_view
from app.services.import_.facts import write_fact
from tests.services.folio_health.test_missing import holding, NOW, SEEN
from tests.services.import_.source_layer.builders import make_member


def setup_health(db, registered=False, source='cas_cams'):
    member = make_member(db)
    folio, record = holding(db, member)
    for fact, value in [('nominee', {'registered': registered, 'names': ['Priya'] if registered else None}),
                        ('kyc', 'not_ok'), ('email', 'rahul@gmail.com')]:
        write_fact(db, folio_id=folio.id, fact=fact, value=value, state='known',
                   reason='from_request' if fact == 'email' else None, source=source,
                   as_of=SEEN, import_id=record.id)
    return member, folio, record


def test_nominee_missing_from_detailed_cas(db_session):
    member, folio, _ = setup_health(db_session)
    view = health_view(db_session, user_id=member.user_id, member_id=None, now=NOW)
    assert {r['check'] for r in view.rows} == {'nominee_missing', 'kyc_action', 'mobile_unknown'}
    assert view.counts == dict(nominee_missing=1, kyc_action=1, contact_differs=0, missing=0, all_good=0)
    assert view.banners[0]['email_masked'] == 'r••••@gmail.com'
    assert view.all_folios[0]['folio_masked'] == '••••01/1'


def test_names_map_without_inventing_share(db_session):
    member, _, _ = setup_health(db_session, True)
    view = health_view(db_session, user_id=member.user_id, member_id=member.id, now=NOW)
    assert view.all_folios[0]['nominee'] == dict(state='set', names=[dict(name='Priya', share=None)], yes_no_only=False)


def test_family_scope_and_member_scope(db_session):
    from fastapi import HTTPException
    import pytest
    member, _, _ = setup_health(db_session)
    other = make_member(db_session)
    with pytest.raises(HTTPException) as error:
        health_view(db_session, user_id=other.user_id, member_id=member.id, now=NOW)
    assert error.value.status_code == 404


def test_nominee_unknown_summary_has_reason_sentence(db_session):
    member, folio, _ = setup_health(db_session)
    from app.models.folio_fact import FolioFact
    fact = db_session.query(FolioFact).filter_by(folio_id=folio.id, fact='nominee').one()
    fact.state, fact.value, fact.value_encrypted = 'unknown', None, None
    fact.reason, fact.source = 'summary_statement', 'mfcentral_summary'
    db_session.flush()
    result = health_view(db_session, user_id=member.user_id, member_id=None, now=NOW)
    row = next(r for r in result.rows if r['check'] == 'nominee_unknown')
    assert row['detail'] == 'A summary CAS lists holdings only, no transactions or nominees.'
    assert row['source']['kind'] == 'mfcentral'


def test_kyc_cas_not_ok_vs_mfcentral_on_hold(db_session):
    from datetime import date
    member, folio, _ = setup_health(db_session)
    write_fact(db_session, folio_id=folio.id, fact='kyc', value='on_hold', state='known',
               reason=None, source='mfcentral_detailed', as_of=date(2026, 10, 31), import_id=None)
    result = health_view(db_session, user_id=member.user_id, member_id=None, now=NOW)
    row = next(r for r in result.rows if r['check'] == 'kyc_action')
    assert (row['label'], row['source']['kind']) == ('KYC on hold', 'mfcentral')


def test_confirm_calls_health_hooks(db_session, monkeypatch):
    from app.services.import_ import after_confirm
    from app.services.folio_health import fix, view
    from tests.services.import_.test_after_confirm import statement
    calls = []
    monkeypatch.setattr(fix, 'clear_fix_marks_for_import', lambda *a, **kw: calls.append('clear'))
    monkeypatch.setattr(view, 'notify_folio_health_changes', lambda *a, **kw: calls.append('notify'))
    member, folio, record = setup_health(db_session)
    parsed = statement(SEEN)
    person = after_confirm.ConfirmedPerson(record.id, member.id, [folio.id], {parsed.schemes[0].key: folio.id})
    after_confirm.after_confirm(db_session, user_id=member.user_id, people=[person],
                                parse_result=parsed, before_values={}, now=NOW)
    assert calls == ['clear', 'notify']


def test_first_import_notifies_even_when_parser_already_wrote_drafts(db_session, monkeypatch):
    from app.services.import_ import after_confirm
    from tests.services.import_.test_after_confirm import statement
    calls = []
    monkeypatch.setattr('app.services.folio_health.view.notify', lambda *a, **kw: calls.append(kw))
    member, folio, record = setup_health(db_session)
    parsed = statement(SEEN)
    parsed.folio_facts.clear()
    person = after_confirm.ConfirmedPerson(record.id, member.id, [folio.id], {parsed.schemes[0].key: folio.id})
    after_confirm.after_confirm(db_session, user_id=member.user_id, people=[person],
                                parse_result=parsed, before_values={}, now=NOW)
    assert len(calls) == 1
