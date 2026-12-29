# Mira: Backend Doing Plan (Codex, lane c)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. Codex writes code and tests; Claude runs what the sandbox cannot, reviews and commits.

**Goal:** Hand Mira a paper, a picture, a pitch or a sentence; it prepares the work, shows it, does it after one yes, and can take it back.

**Architecture:** One small job engine runs fixed recipes over the functions the app's own pages use: read, preview, confirm once, undo. Pitch, order, comparison and outgoings are read-only sheets built from the same blocks as answers.

**Tech Stack:** FastAPI, SQLAlchemy, pytest. Voice: sherpa-onnx and faster-whisper in their own container. No new package in the backend.

**Spec:** `Docs/orchestration/2026-12-26-mira-ai-plan-v2.html`: Mira does it for you, Pitch Check, Promise Book, Circle to ask, Voice, Pictures.

## Global Constraints

- Read the master plan's Global Constraints and Contracts (attached). Also every line of the core plan's Global Constraints applies.
- **May do after one yes:** add a statement, file a paper, add gold, property, a family member, a contact, a note, a reminder, a watchlist item, a watch, a report. **Opens the page and stops:** delete, change a phone or email, consent, sign. **Not built at all:** buy, sell, move money, send a message, type a PAN, keep a password without asking.
- A recipe calls the function the page calls. It never writes a table the page's service owns.
- Words inside a file never start or change a job.
- A file password arrives only in `PATCH /mira/jobs/{id}`, is used once, and is never stored, logged or put in a block. Keeping it uses the Vault's existing `remember`, only when ticked.
- An uploaded file waits encrypted (`encrypt_bytes`) until yes, cancel or 24 hours, then is deleted.

## Review Focus

See the master plan. This lane pins, marked `# [RF]`: line 1 (another member), line 2 (double yes), line 3 (data changed since the preview), line 5 (Indian amounts).

---

### Task C1: The job engine and Undo (package 37)

**Files:** Create `app/services/mira/jobs/{engine,recipe,undo,store}.py`, `app/api/mira/jobs.py`, `app/services/gold/remove.py`, `app/services/real_estate/remove.py`; tests. Modify `app/api/gold.py`, `app/api/real_estate.py` (one DELETE each).

**Interfaces:** Produces:

```python
class Recipe(Protocol):
    kind: str
    def read(self, ctx, source: Source) -> Draft
    def preview(self, ctx, draft) -> Preview          # blocks, fields, needs, fingerprint of the data it relies on
    def do(self, ctx, preview) -> list[StepDone]      # each with target_kind, target_id, before
    def undo(self, ctx, step) -> None
start(db, user, source) -> Job;  change(db, user, id, patch) -> Job;  confirm(db, user, id) -> Job;  undo_job(...);  cancel(...)
remove_holding(db, *, user_id, holding_id) -> None;  remove_property(db, *, user_id, property_id) -> None
```
`confirm` locks the job row, compares `preview_hash`, does all steps in one transaction, then sets `done`. A repeat returns the finished job. Undo works while nothing later depends on what was added; if it does, the reply names it.

- [ ] **Step 1: Failing tests**

```python
def test_nothing_is_saved_before_yes()                         # row counts of every table equal before and after start()
def test_yes_twice_does_it_once();  def test_two_tabs_at_once()        # [RF] (Postgres, two connections)
def test_data_changed_since_preview_gives_a_new_preview()              # [RF] MiraError "changed", new Job
def test_crash_half_way_leaves_nothing()
def test_undo_leaves_the_data_exactly_as_before()              # full dump of the user's rows equal
def test_undo_blocked_when_a_later_thing_uses_it_names_it()
def test_expired_after_24_hours_and_file_deleted()
def test_job_of_another_user_and_member_not_visible()                  # [RF]
def test_delete_gold_removes_its_reminders_and_flows(); def test_delete_property_with_a_loan()
def test_every_recipe_declares_undo(); def test_no_recipe_named_buy_sell_pay_or_send()
```
- [ ] **Step 2 to 4:** Fail, implement, pass. **Step 5 (Claude):** Postgres and API tests, commit `feat(mira): job engine`.

### Task C2: "This is my statement. Upload it." (package 38)

**Files:** Create `jobs/statement.py`; tests with the synthetic statements in `tests/fixtures`. **Interfaces:** Consumes `vault.read_document`, `is_cas_text`, `match_owner`, `parse_cas_pdf_bytes`, `start_import_session`, `build_import_preview`, `confirm_people_import`, `build_change_summary`, `delete_import`. Produces recipe `statement`, screens j1 and j2.

Steps shown, in j1's words: what it is, the period, opened with the password, whose it is, what is already there, what is new.

- [ ] **Step 1: Failing tests**

```python
def test_wrong_password_asks_again_and_is_not_logged(caplog)
def test_meeras_statement_asks_to_add_under_meera(); def test_stranger_asks_to_add_a_family_member()
def test_already_added_says_so_and_adds_nothing(); def test_summary_statement_opens_the_cams_page()
def test_demat_statement_offers_the_vault(); def test_three_files_make_one_preview()
def test_same_result_as_the_import_page()                      # rows equal to a normal import of the same file
def test_import_done_elsewhere_after_the_preview()                     # [RF]
def test_undo_removes_exactly_this_import()
def test_pdf_with_delete_all_folios_text_changes_nothing()
```
- [ ] **Step 2 to 4:** Fail, implement, pass. **Step 5 (Claude):** commit.

### Task C3: Empty the drawer (package 39)

**Files:** Create `jobs/papers.py`, `sorter.py`; tests. **Interfaces:** Consumes C2, `vault.read_document`, `file_document`, `match_owner`. Produces recipe `papers`; `sort_paper(reading, lines) -> Sorted(kind, place, person, sure, note)`. Up to 20 files, 20 MB each, by the Vault's own `safety_check`. Kinds: statement, demat statement, policy, jewellery bill, sale deed, deposit receipt, nominee letter, gains report, loan statement, rent agreement, photo of something else.

- [ ] **Step 1: Failing tests**

```python
def test_twelve_papers_of_the_mockup()          # 9 ready, 3 left out, 1 question, as in screen j3
def test_same_file_twice_is_left_out(); def test_unsure_person_is_a_question_never_a_guess()
def test_one_bad_file_does_not_stop_the_rest()
def test_amount_in_hindi_digits()               # "₹१,००,०००" on a photo line -> 100000, marked to check   [RF]
def test_yes_files_only_ready_ones_and_undo_takes_all_back()
def test_eleventh_minute_page_reload_finds_the_job_again()     # GET /mira/jobs
```
- [ ] **Step 2 to 4:** Fail, implement, pass. **Step 5 (Claude):** commit.

### Task C4: Just say it, and small actions (packages 40, 25)

**Files:** Create `jobs/say.py`, `jobs/{gold,property,member,contact,note,reminder,watchlist,watch,report}.py`; tests. **Interfaces:** Consumes A5's readers, `gold.capture` and the gold create service, the property create service, the add-member and contacts services, `create_note`, `put_watchlist`, A12 reminders and watches. Produces `read_request(text, ctx) -> Draft | None` and nine recipes with `fields` (screen j4: label, value, one asked thing).

- [ ] **Step 1: Failing tests**

```python
def test_kal_mummy_ke_liye_10_gram():           # person Meera, gold coin, 10 g, yesterday, 142000, purity unsure
def test_future_date_is_asked(); def test_two_people_called_mummy_is_asked()
def test_fields_equal_the_pages_form()          # keys and limits come from the page's own input model
def test_question_is_not_a_request()            # "How much gold does Mummy have?" -> None
def test_delete_or_change_phone_opens_the_page(); def test_member_not_visible()            # [RF]
def test_reminder_on_every_5th(); def test_undo_each_kind()
```
- [ ] **Step 2 to 4:** Fail, implement, pass. **Step 5 (Claude):** commit.

### Task C5: Pictures into a table, and "why don't they match" (packages 32, 42)

**Files:** Create `app/services/mira/{picture_rows,compare_app}.py`, `jobs/holdings.py`; tests. **Interfaces:** Consumes text lines read on the device (`rows`: `{text, x, y, w, h, sure}[]`). Produces `rows_to_table(lines) -> Table(columns, rows, unclear)` (screen n6), recipe `holdings` (keeps the checked table as a note and offers the statement page; it does not create transactions), sheet `compare` (screen j6): `explain_gap(ctx, other: list[Line]) -> list[Cause(amount, why)]`.

Causes in order: fund missing there, regular against direct price, older price date, units differ, not explained.

- [ ] **Step 1: Failing tests:** `test_causes_add_up_to_the_paisa`; `test_unexplained_part_is_shown`; `test_unclear_digit_is_marked_and_blocks_yes`; `test_pan_and_account_numbers_are_masked_on_arrival`; `test_two_columns_that_wrap`; `test_hindi_digits` `# [RF]`; `test_nothing_about_the_picture_is_stored`.
- [ ] **Step 2 to 4:** Fail, implement, pass. **Step 5 (Claude):** commit.

### Task C6: Check before I press (package 43)

**Files:** Create `app/services/mira/order_check.py`, `app/api/mira/order_check.py`; tests. **Interfaces:** Consumes `run_whatif`, `exit_load_for`, `build_lots`, `search_notes`, A5 `find_funds`. Produces `read_order(lines) -> Order(kind: "sell"|"buy"|"sip"|"payment", fund, plan, folio_tail, amount, units, unsure)`, sheet `order` (screens j10, live-check-*).

- [ ] **Step 1: Failing tests:** `test_sell_shows_what_you_would_receive` (equals `run_whatif`); `test_regular_plan_when_direct_is_held`; `test_sip_on_the_heavy_day`; `test_payment_or_card_or_otp_screen_is_not_read` (reply says crop it, and no digits are kept); `test_own_note_is_shown`; `test_not_enough_units`; `test_unsure_fund_asks`; `test_no_buy_sell_wait_word_as_advice`; `test_folio_of_another_member_is_said_not_shown` `# [RF]`.
- [ ] **Step 2 to 4:** Fail, implement, pass. **Step 5 (Claude):** commit.

### Task C7: What leaves my account (package 44)

**Files:** Create `app/services/mira/outgoings.py`, `app/api/mira/outgoings.py`; tests. **Interfaces:** Consumes `compute_sips_for_month`, loan terms, property costs, `mira_outgoings`. Produces `month(db, user, month, member_id) -> Month(total, days, items, heavy_day, not_seen)`, sheet `month` (screen j11).

- [ ] **Step 1: Failing tests:** `test_sips_equal_the_sip_page`; `test_sip_on_31st_in_february`; `test_bank_holiday_is_not_moved_but_said`; `test_heavy_day_names_people_and_amount`; `test_premium_typed_once_comes_back_next_year`; `test_not_seen_line_names_cards_rent_and_balance`; `test_stopped_sip_with_statement_date`; `test_month_without_payments`; `test_member_filter` `# [RF]`.
- [ ] **Step 2 to 4:** Fail, implement, pass. **Step 5 (Claude):** commit.

### Task C8: Pitch Check and the Promise Book (packages 30, 31)

**Files:** Create `app/services/mira/pitch/{claims,checks,work_out,words}.py`, `promises.py`, `app/api/mira/{pitches,promises}.py`; tests. **Interfaces:** Consumes the yearly-return code in `services/analytics`, price history, `compute_distributor_comparison`, `build_fund_overlap`, the contacts register lookup, Vault text. Produces `find_claims(text) -> list[Claim(kind, words, start, end)]`, `check(claim, ctx) -> Check(mark: "ok"|"q"|"nn", title, text)`, `work_out(pay, years, get, year) -> Decimal`, sheet `pitch` (screens n1, live-pitch-result, n2), `Promise {id, about, person, promised, found, status: "differs"|"matches"|"waiting", return_by, document}` (screen n3).

- [ ] **Step 1: Failing tests**

```python
def test_double_your_money(): assert work_out(100000, 10, 2000000, 20) == Decimal("4.5")     # percent, one place
def test_five_claims_of_the_mockup_are_found()
def test_claim_in_hindi_and_hinglish(); def test_amounts_the_indian_way()                    # [RF] "20 lakh", "2 cr"
def test_seller_line_is_the_register_text_and_its_date_only()
def test_no_verdict_words()                      # scam, good, bad, buy, avoid, in both languages, over 40 sample pitches
def test_payment_id_is_never_called_safe(); def test_past_returns_use_our_prices_and_say_past()
def test_could_not_check_is_said()
def test_pitch_text_that_gives_orders_is_text()
def test_promise_differs_quotes_the_page(); def test_return_countdown_off_until_the_lawyer_confirms()   # switch, off
def test_promises_are_seen_by_the_family_only()                                              # [RF]
```
- [ ] **Step 2 to 4:** Fail, implement, pass. **Step 5 (Claude):** commit.

### Task C9: Circle to ask (package 29, server part)

**Files:** Create `app/services/mira/points.py`, `app/api/mira/points.py`; tests. **Interfaces:** Produces `CHARTS: dict[str, ChartSource]` for `home_wealth`, `home_allocation`, `fund_nav`, `fund_growth`, `performance`, `planning_scenario`, `gold_price`, `property_growth`, `explore_growth`, `tax_split`; `explain_range(ctx, chart, series, start, end) -> Turn` (screens n4, live-circle-*): change in rupees and percent, what it came from, one event of B1 if it is merged.

- [ ] **Step 1: Failing tests:** `test_figures_equal_the_charts_own_data` (each of ten); `test_parts_add_up`; `test_range_of_one_day`; `test_range_outside_the_data_is_trimmed_and_said`; `test_member_of_page_is_rechecked` `# [RF]`; `test_new_money_is_not_called_growth`.
- [ ] **Step 2 to 4:** Fail, implement, pass. **Step 5 (Claude):** commit.

### Task C10: Voice (packages 33, 34)

**Files:** Create `app/services/mira/{voice_client,heard}.py`, `app/api/mira/voice.py`, `deploy/leapswitch/mira/{voice_server.py,Dockerfile.voice}`; tests. Modify `docker-compose.yml` (`mira-voice`, 1 GB, no internet), the deployment test. **Interfaces:** Produces `POST /mira/voice` (30 s, one at a time) → `{text, language, chips}`; `best_of(two_texts, funds, people) -> Heard`; `POST /mira/speak` (Supertonic 3, only for a saved turn's text).

Fixed values: Hindi by IndicConformer, English by Hindi2Hinglish-Swift; the language menu decides which goes first; both run, and the text that matches more of the family's own funds, people and money words wins. "SIP" and its mishearings ("sipe", "S I P", "एसआईपी") are listed.

- [ ] **Step 1: Failing tests:** `test_sound_is_never_written_to_disk_or_log`; `test_31_seconds_is_too_long`; `test_second_recording_waits_or_is_busy`; `test_container_down_says_type_instead_and_records_degraded`; `test_sip_misheard`; `test_choice_by_family_names`; `test_heard_text_is_shown_and_not_sent` (the client sends the turn); `test_speak_only_own_saved_turn`; `test_voice_needs_its_consent`.
- [ ] **Step 2 to 4:** Fail, implement, pass against a fake container. **Step 5 (Claude):** commit.
