from tests.api.test_imports_confirm_new_funds import upload_session, _confirm


def test_confirm_response_has_one_summary_per_person(client, upload_session):
    headers, _, preview = upload_session(family=True)
    body = _confirm(client, headers, preview)
    assert len(body['people']) == 2
    for person in body['people']:
        summary = person['change_summary']
        assert summary['member_id'] == person['member_id']
        assert summary['member_name'] == person['name']
        assert summary['new_transactions'] == person['added']
        assert summary['new_funds'] == [f['scheme_name'] for f in person['new_funds']]


def test_onboarding_upload_has_no_new_funds(client, upload_session):
    headers, _, preview = upload_session('onboarding_upload', family=True)
    body = _confirm(client, headers, preview)
    assert all(p['change_summary']['new_funds'] == [] for p in body['people'])
