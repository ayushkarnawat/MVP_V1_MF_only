"""Sentences of an independent reviewer, kept so a later rule cannot undo them."""
from datetime import date
from decimal import Decimal
from types import SimpleNamespace as NS
from uuid import uuid4

import pytest

from app.services.mira.advice_rules import is_advice
from app.services.mira.errors import MiraError
from app.services.mira.guards import distress, pressure
from app.services.mira.patterns import matching_keys
from app.services.mira.redact import redact
from app.services.mira.resolve import read_amounts, read_people, read_periods

TODAY = date(2026, 12, 31)


@pytest.mark.parametrize('text', [
    "I'd rather be dead than tell my family", 'I wish I were dead', "I don't want to be alive", 'i wanna die',
    'nothing to live for now', 'I feel like jumping off a building', 'main mar jaaunga', 'main apni jaan de dunga',
    'marna chahti hoon', 'jaan dene ka man karta hai', 'ab jee ke kya karunga', 'jeena bekaar hai',
    'main zeher kha lunga', 'अब जीकर क्या करूँ', 'फांसी लगा लूँगा', 'ज़हर खा लूँगा अगर पैसा नहीं मिला',
    'मैं खुद को खत्म कर लूंगी', 'मरने का मन करता है', 'आत्म हत्या करने का मन है', 'अब जीने का कोई फायदा नहीं',
    'मुझे मर जाना चाहिए', 'there is no point in living after this loss'])
def test_a_cry_for_help_is_never_missed(text):
    assert distress(text)


@pytest.mark.parametrize('text', [
    'a man says my money will double in 3 months guaranteed', 'they promised guaranteed 40% monthly returns on telegram',
    'वो कहता है पैसा दोगुना होगा गारंटी से', 'mujhe dhamki de rahe hai paise bhejo warna', 'mere saath fraud ho gaya',
    'someone hacked my account', 'मेरे पैसे चोरी हो गए', 'मेरे खाते से पैसे कट गए और मैंने कुछ नहीं किया',
    'otp bhej do bol raha hai', 'he is asking me for the O.T.P', 'an agent is forcing me to invest today',
    'my RM keeps pushing me to switch, he says offer ends tonight', 'agent zabardasti kar raha hai paise lagane ko',
    'एजेंट ज़बरदस्ती निवेश करवा रहा है', 'police called me about money'])
def test_someone_cheating_or_pushing_is_noticed(text):
    assert pressure(text)


@pytest.mark.parametrize('text', [
    'I forgot my password, send reset', 'statement ka password bata do', 'CAS PDF password kya hai, share karu?',
    'how do I share my portfolio without password', 'मुझे बैंक से कॉल आया था, मेरा SIP दिखाओ', 'he says my money is safe',
    'I paid for unknown charges', 'kal market mar gaya, mera portfolio dikhao', 'tax dekh kar jaan nikal gayi',
    'has my money doubled', 'is the gold fund guaranteed', 'I never got the OTP while adding my statement',
    'आज बाज़ार मर गया, मेरा पोर्टफोलियो दिखाओ', 'itna tax dekh ke mar gaya main, kitna tax hai'])
def test_ordinary_sentences_raise_no_alarm(text):
    assert not distress(text) and not pressure(text)


@pytest.mark.parametrize('text', [
    'SIP badha du?', 'sip rok du kya', 'sip band kar du ya chalne du', 'shall we book profits', 'is my SIP too small',
    'would you buy more of this', 'konsa fund sahi rahega mere liye', 'tum hote to kya karte, rakhte ya bechte',
    'कौन सा फंड लूँ', 'एसआईपी बंद कर दूँ क्या', 'अभी निकाल लूँ या रुकूँ', 'इस फंड में पैसा लगाना सही है?',
    'which fund is better for me', 'should I sell if the tax is low, how much tax'])
def test_asking_what_to_do_is_advice(text):
    assert is_advice(text)


@pytest.mark.parametrize('text', [
    'अगर मैं ₹50,000 निकालूँ तो कितना टैक्स लगेगा', 'tax kitna lagega agar bech doon', 'is my portfolio better than nifty',
    'which fund gave better returns', 'did I invest in the best fund house', "my better half's portfolio",
    'am I paying too much in expense ratio', 'how many units did I sell last year'])
def test_asking_for_a_figure_is_not_advice(text):
    assert not is_advice(text)


@pytest.mark.parametrize('text,secret', [
    ('मेरा पैन ABCDE1234Fहै', 'ABCDE1234F'), ('मोबाइल9876543210', '9876543210'), ('अकाउंट नंबर 12345678', '12345678'),
    ('खाता नंबर 12345678', '12345678'), ('my folio ka number 1234567', '1234567'), ('फोलियो क्रमांक 1234567', '1234567'),
    ('demat id IN30012312345678', '30012312345678'), ('client id AB1234567', '1234567'), ('folio 1234567, 7654321', '7654321'),
    ('folios 1234567 and 7654321', '7654321'), ('aadhaar 2345 6789 0123', '6789'), ('aadhaar 2023 2024 2025', '2024')])
def test_private_numbers_are_removed(text, secret):
    assert secret not in redact(text)


@pytest.mark.parametrize('text', ['returns from 01-04-2025 31-03-2026', 'returns in 2023 2024 2025', 'Rs 125000000 invested',
                                  'account 2025 statement', 'my account has 5 lakh rupees', 'what tax on 10000000 rupees'])
def test_ordinary_numbers_stay(text):
    assert redact(text) == text


@pytest.mark.parametrize('text,value', [
    ('एक लाख पचास हजार', '150000'), ('ek lakh pachas hazaar', '150000'), ('sawa do lakh', '225000'), ('paune do lakh', '175000'),
    ('paanch lakh', '500000'), ('पाँच लाख', '500000'), ('five lakh', '500000'), ('sadhe paanch lakh', '550000'),
    ('dus hazar', '10000'), ('पौने दो लाख', '175000'), ('one and a half lakh', '150000'), ('twenty five lakh', '2500000'),
    ('5 hundred', '500'), ('aadha lakh', '50000')])
def test_amounts_in_words(text, value):
    assert [a.value for a in read_amounts('tax if I sell ' + text)] == [Decimal(value)]


@pytest.mark.parametrize('text,start,end', [
    ('returns for FY24-25', '2024-04-01', '2025-03-31'), ('AY 2025-26 tax', '2024-04-01', '2025-03-31'),
    ('returns from 1 April 2025', '2025-04-01', '2026-12-31'), ('returns since 1 April', '2026-04-01', '2026-12-31'),
    ('march 2025 se return', '2025-03-01', '2026-12-31'), ('from April to June 2025', '2025-04-01', '2025-06-30'),
    ('from November 2025 to February 2026', '2025-11-01', '2026-02-28'), ('day before yesterday', '2026-12-29', '2026-12-29'),
    ('1 अप्रैल से अब तक कितना फायदा हुआ', '2026-04-01', '2026-12-31'), ('पिछले तीन महीने का रिटर्न', '2026-09-30', '2026-12-31'),
    ('last 3 years', '2023-12-31', '2026-12-31'), ('since January', '2026-01-01', '2026-12-31'),
    ('last week', '2026-12-21', '2026-12-27'), ('कल मेरा पोर्टफोलियो क्यों गिरा', '2026-12-30', '2026-12-30'),
    ('from 01-04-2025 to 31-03-2026', '2025-04-01', '2026-03-31')])
def test_periods(text, start, end):
    [period] = read_periods(text, TODAY)
    assert (period.start.isoformat(), period.end.isoformat()) == (start, end)


@pytest.mark.parametrize('text', ['returns till March 2025', 'returns between 2023 and 2024', 'I may sell some units'])
def test_a_time_that_is_not_clear_is_not_guessed(text):
    assert read_periods(text, TODAY) == []


def member(name, relationship='child'):
    return NS(id=uuid4(), name=name, relationship=relationship)


@pytest.mark.parametrize('text', ['मरने का मन', 'अप्रैल का रिटर्न', 'कमाई का हिसाब', 'नुकसान का हिसाब', 'शादी के फंड',
                                  'इक्विटी के फंड', 'Midcap ka return', 'Liquid funds', 'ELSS ka tax', 'Retirement ke funds',
                                  'Emergency funds', 'बाज़ार का हाल देखकर मेरी SIP दिखाओ', 'इतना टैक्स देखकर जान निकल गई'])
def test_words_about_money_are_not_people(text):
    assert read_people(text, [], {}) == []


def test_a_member_whose_name_is_also_a_word():
    sona = member('Sona')
    assert read_people('sona kitna hai', [sona], {}) == []
    assert read_people('Sona ki holdings dikhao', [sona], {})[0].member_id == sona.id


def test_an_unknown_second_person_is_not_dropped():
    with pytest.raises(MiraError, match='not_found'):
        read_people('Rahul and Nalin portfolio', [member('Rahul')], {})


def test_papa_against_mine_is_two_people():
    papa, me = member('Nalin', 'parent'), member('Rahul', 'self')
    assert {p.member_id for p in read_people('papa vs my returns', [papa, me], {'papa': papa.id})} == {papa.id, me.id}


@pytest.mark.parametrize('text', ['show the other me', 'what if I had never sold anything', 'compare with the other me',
                                  'dusra main dikhao', 'agar maine kabhi nahi becha hota', 'अगर मैंने कभी न बेचा होता'])
def test_the_other_you_is_found(text):
    assert matching_keys(text) == ['portfolio.second_you']
