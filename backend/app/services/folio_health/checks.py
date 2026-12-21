from collections import Counter
from typing import Literal

from app.services.import_.facts import _canonical, hash_text
from app.services.import_.unknown_reasons import UnknownReason, reason_sentence

CheckKind = Literal['nominee_missing', 'nominee_unknown', 'kyc_action', 'kyc_unknown',
                    'contact_differs', 'mobile_unknown', 'missing_from_statement', 'units_differ']
Severity = Literal['high', 'medium', 'info']


def contact_outliers(folios, members, hashes):
    result = set()
    for member_id, member in members.items():
        group = [f for f in folios if f.household_member_id == member_id]
        counts = Counter(hashes[f.id].get('email') for f in group if hashes[f.id].get('email'))
        if not counts:
            continue
        tied = sorted(h for h, count in counts.items() if count == max(counts.values()))
        own = hash_text(_canonical(member.email)) if member.email else None
        common = own if own in tied else tied[0]
        result.update(f.id for f in group if hashes[f.id].get('email') and hashes[f.id]['email'] != common)
    return result


def checks_for(folio, facts):
    result = []
    for fact, unknown in [('nominee', 'nominee_unknown'), ('kyc', 'kyc_unknown'), ('mobile', 'mobile_unknown')]:
        stored = facts.get(fact)
        if stored is None or stored.state != 'known':
            reason = stored.reason if stored and stored.reason in UnknownReason._value2member_map_ else 'not_in_source'
            detail = reason_sentence(UnknownReason(reason), fact_label=fact,
                                     date=str(stored.as_of) if stored else '', flag='off')
            result.append((unknown, 'info', f'{fact.capitalize()} unknown', detail, stored))
    nominee = facts.get('nominee')
    if nominee and nominee.state == 'known' and nominee.value['registered'] is False:
        result.append(('nominee_missing', 'high', 'No nominee', None, nominee))
    kyc = facts.get('kyc')
    if kyc and kyc.state == 'known':
        status = str(kyc.value).strip().lower().replace(' ', '_')
        if status in ('not_ok', 'on_hold', 'rejected'):
            label = 'KYC not validated' if kyc.source.startswith('cas') else 'KYC ' + status.replace('_', ' ')
            result.append(('kyc_action', 'medium', label, kyc.reason, kyc))
    if folio.units_check == 'differs':
        result.append(('units_differ', 'medium', 'Units differ',
                       f'Units differ from your statement by {folio.units_check_diff}', None))
    return result
