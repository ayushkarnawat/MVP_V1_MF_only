# Mira: Backend Thinking Plan (Codex, lane b)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. Codex writes code and tests; Claude runs what the sandbox cannot, reviews and commits.

**Goal:** Mira notices what happened, connects it to this family's money, works out why, and talks about it.

**Architecture:** A night job turns news and prices into a few shared events, then lays each one over a family's money map. Fixed recipes test guesses against data. The language model only puts finished facts into words, and every sentence is checked.

**Tech Stack:** FastAPI, SQLAlchemy, VM cron, pytest. Sums in `Decimal` with the standard library. No new package.

**Spec:** `Docs/orchestration/2026-12-26-mira-ai-plan-v2.html`: Mira thinks (all parts), How fresh can it be, Night work.

## Global Constraints

- Read the master plan's Global Constraints and Contracts (attached). Also every line of the core plan's Global Constraints applies: no user id in inputs, `Decimal`, small files, found-by-folder routes, `record_degraded`, Codex's test limits.
- Fund values change once a day and news is 2 to 5 hours old. Every reply that uses either says its date.
- Mira says "likely" unless a check proves it. An open point is shown, not hidden.
- Nothing here writes to a news, price, holding or score table.
- One person's trade or note reaches another only if the app already shows it to them.
- Foreign markets are named "US index funds", never the index itself.

## Review Focus

See the master plan. This lane also pins, marked `# [RF]`: a goal, clash or pop-up about a member the viewer may not see (line 1); the model silent or inventing figures (line 4). Of its own: a brand-new user with no history gets no pop-up and no invented lives.

---

### Task B1: The world board (package 46)

**Files:** Create `app/services/mira/world/{events,moves,tags}.py`, `app/scripts/mira_world.py`; tests `test_world.py`. Modify `deploy/leapswitch/crontab.leapswitch` (after each news refresh, and 02:00), the admin job catalog.

**Interfaces:** Consumes `NewsItem.entity_tags`, `load_dictionaries`, daily fund prices. Produces `WorldEvent(id, kind: "market"|"sector"|"policy"|"commodity", title, starts_at, moves: tuple[Move, ...], tags, source_urls)`, `Move(name, change_pct: Decimal, on: date, stands_for: str)`; `build_events(db, now) -> int`; `events_since(db, since) -> list[WorldEvent]`.

- [ ] **Step 1: Failing tests**

```python
def test_many_headlines_about_one_thing_become_one_event()     # 9 headlines on chip limits -> 1 event, 9 urls
def test_event_needs_a_move_or_an_official_source()            # talk with no price move and no RBI/PIB source is dropped
def test_moves_come_from_index_funds_and_are_named_so()        # "US index funds"
def test_running_twice_changes_nothing(); def test_no_personal_column_is_read()
def test_title_with_an_instruction_is_kept_as_text_only()
def test_no_price_yet_is_none_not_zero()
```
- [ ] **Step 2 to 4:** Fail, implement, pass. Grouping: same entity tag within 48 hours. **Step 5 (Claude):** commit.

### Task B2: The money map (package 47)

**Files:** Create `app/services/mira/money_map.py`; test. **Interfaces:** Produces `build_map(db, user, member_id | None, today) -> MoneyMap` with `sectors`, `companies`, `funds`, `goals`, `loans`, `dates` (each `Exposure(name, amount, share_pct, owners, through)`); `touches(event, map) -> Touch | None` (`Touch(amount, share_pct, owners, funds, change_rupees)`).

- [ ] **Step 1: Failing tests**

```python
def test_sector_total_equals_the_home_allocation_page()
def test_company_amount_is_fund_value_times_its_weight()
def test_share_that_could_not_be_read_is_reported()            # "we could read 91% of your holdings"
def test_event_that_touches_nothing_is_none()                  # silver headline, no silver
def test_member_hidden_from_viewer_is_not_in_the_map()         # [RF]
def test_sold_out_fund_is_not_in_the_map()
```
- [ ] **Step 2 to 4:** Reuse `load_allocation`, `build_composition` and `services/analytics/lookthrough.py`. **Step 5 (Claude):** commit.

### Task B3: While you were away (package 48)

**Files:** Create `app/services/mira/briefing.py`, `app/api/mira/{briefing,reactions}.py`, `app/scripts/mira_briefings.py`; tests. Cron: 02:20 for everyone active in 30 days, then a refresh for the changed families after prices land.

**Interfaces:** Consumes B1, B2, `mira_preferences.last_seen_at`. Produces `make_briefing(db, user, since, until) -> BriefingFacts | None`, `current(db, user, now) -> Briefing | None`, routes `GET /mira/briefing`, `POST /mira/reactions`.

Fixed rules: score = rupees moved ÷ family total, doubled for a goal due within two years or a limit crossed, halved for a kind the user waved away twice. Show the top one if it is at least 0.10% of the total or ₹2,000, whichever is larger. Once a visit, a visit being a login or 4 hours without use. "Since" is the last visit, at most 30 days. The four buttons of screen k1, in that order. Never a sound.

- [ ] **Step 1: Failing tests**

```python
def test_quiet_day_gives_nothing(); def test_biggest_rupee_effect_is_named_first()
def test_gain_elsewhere_is_told_too()                  # "Your other funds more than made up for it"
def test_not_in_your_prices_yet_line()                 # Friday night US news, prices of Thursday
def test_shown_once_a_visit_and_not_again_on_refresh(); def test_two_tabs_show_one()
def test_away_six_months_says_since_30_days(); def test_new_user_without_a_portfolio_gets_nothing()   # [RF]
def test_popup_switch_off(); def test_every_figure_is_in_facts_json()
def test_hindi_briefing_has_the_same_figures()
```
- [ ] **Step 2 to 4:** Fail, implement, pass. The sentence comes from templates here; B9 may reword it later. **Step 5 (Claude):** commit.

### Task B4: The detective (package 49)

**Files:** Create `app/services/mira/detective/{recipes,checks,confidence}.py`; tests. **Interfaces:** Produces `investigate(ctx, subject: Subject) -> Investigation` (`noticed`, `guesses: list[Guess(text, verdict: "x"|"ok"|"q", evidence)]`, `sure_pct: int`, `open_points`); skill `explain.why_moved`; `score_yesterday(db, on)`.

Four recipes: a fund moved, the total moved, a sector moved, a SIP did not go through. Fund recipe, in order: problem in the fund (against similar funds), whole market (broad index funds), sector or theme (sector funds and events), new money or a sale. `sure_pct`: 30, plus 20 for each guess ruled out, plus 20 for an event dated before the move, at most 90.

- [ ] **Step 1: Failing tests**

```python
def test_fund_fell_with_its_sector():   # verdicts x, x, ok, and an open point; blocks are a "timeline" and a "sure" chart, as in k2
def test_fund_fell_alone_names_the_fund(); def test_event_after_the_move_is_not_a_cause()
def test_never_100(); def test_nothing_fits_says_cannot_tell()
def test_yesterdays_wrong_guess_is_said_next_time()
def test_similar_funds_fewer_than_five_is_an_open_point()
```
- [ ] **Step 2 to 4:** Fail, implement, pass. **Step 5 (Claude):** commit.

### Task B5: Six questions and goals (package 53)

**Files:** Create `app/services/mira/{goals,about_me}.py`, `app/api/mira/goals.py`; tests. **Interfaces:** Produces `read_goal(text, today) -> GoalDraft(name, kind, amount, target_date, missing)`; `GET, PUT /mira/goals`; `about(db, user) -> About(comfort, emergency_months, loans, limits)` (comfort and emergency money on one row with goal `about_me`, loans from the app, limits from `mira_memories` kind `limit`); `what_i_know(db, user) -> list[Block]` (screen k6: Right, Change, Forget).

The six questions: what for, how much, by when, how a fall would feel, emergency money, loans. Each can be skipped, and is asked once. First offers come from `users.primary_goals`. `college`, `retirement` and `parents` are not movable. Prices rise 6% a year, shown as "Cost by then".

- [ ] **Step 1: Failing tests**

```python
def test_europe():      # "Take my parents to Europe in 2029, around 8 lakh" -> own, "Take my parents to Europe", 800000, 2029
def test_missing_amount_is_asked_not_guessed(); def test_year_in_the_past_is_asked()
def test_cost_by_then(): assert cost_by_then(Decimal("800000"), 3) == Decimal("952812.80")
def test_goal_of_hidden_member_not_found()      # [RF]
def test_forget_deletes_the_row(); def test_skipped_question_is_not_asked_again()
```
- [ ] **Step 2 to 4:** Fail, implement, pass. **Step 5 (Claude):** commit.

### Task B6: 1,000 lives (package 54)

**Files:** Create `app/services/mira/lives/{returns,save,spend,together,shape}.py`, `app/api/mira/lives.py`; tests. **Attach:** Docs/orchestration/mira-reference/behaviour/deepdemo.js (the approved demo: same sums and texts, but real past months in place of invented swings).

**Interfaces:** Consumes B5. Produces `monthly_returns(db, member_ids, today) -> Months(values, months_of_history, filled_from)`, `run_lives(LivesIn, months, seed) -> LivesOut`, `one_life(LivesIn, months, seed, life) -> OneLife`; routes `POST /mira/lives`, `/mira/lives/one`.

Fixed rules: each life draws 12-month blocks of the family's own past monthly returns, with repeats. A fund younger than 36 months borrows its category's months, and the reply says so. Fewer than 36 months in all: no lives, a `missing` block. Each month: add the SIP, then the return. Spending: take out first, rising 6% a year. "All": one pot, goals paid by date; a goal it cannot meet takes what is there. The seed comes from the user id and the goal, so the same question gives the same dots. 44 columns. "What helps most" tries each movable goal one year later and ₹5,000 more a month, and names the best. A moved goal costs more.

- [ ] **Step 1: Failing tests**

```python
def test_flat_returns_match_the_plain_sum()            # every month 0% -> all 1,000 end at pot + months * monthly
def test_same_question_same_lives(); def test_lives_add_up_to_1000()
def test_one_life_ends_where_its_dot_stands()
def test_later_goal_costs_more(); def test_college_is_never_suggested_to_move()
def test_together_never_beats_alone()                  # per goal
def test_spending_that_runs_out_gives_the_year()
def test_new_user_gets_missing_not_lives()             # [RF]
def test_words_never_promise()                         # no "you will have" in any sentence
def test_under_two_seconds_for_all_goals()             # 1,000 lives, 120 months, 4 goals, with help
```
- [ ] **Step 2 to 4:** Fail, implement, pass. **Step 5 (Claude):** commit.

### Task B7: The you who did nothing, and family against itself (packages 55, 56)

**Files:** Create `app/services/mira/{second_you,family_clash}.py`; tests. **Interfaces:** Consumes transactions, daily prices, `sip_streams`, `run_whatif`, `exit_load_for`, B3's reactions. Produces `second_you(ctx, member) -> SecondYou(you, other, difference, decisions, points)`, sheet `second_you`, skill `portfolio.second_you`; `find_clashes(db, user, today) -> list[Clash]`, which B3 may show and screen x2 displays.

Fixed rules: the second you keeps every SIP at its first amount, never switches or sells, from the first transaction. Money not invested is counted as cash with no interest. A decision is a stopped or restarted SIP, a sale, a switch or a changed amount. The two largest and "Your other N decisions" are shown, good ones too. It opens only when the user asks. A clash: within 60 days one member sells and another buys the same fund, both shown to the viewer today. The cost is exit load plus tax. "You are both right" silences that pair for a year.

- [ ] **Step 1: Failing tests**

```python
def test_decisions_add_up_to_the_difference()
def test_no_decisions_gives_zero_and_a_kind_line(); def test_good_decision_counts_as_plus()
def test_merged_or_closed_fund_is_carried_to_its_new_fund(); def test_statement_gap_is_said()
def test_second_you_never_appears_in_a_briefing()
def test_clash_needs_both_members_visible()           # [RF]
def test_clash_cost_is_whatif_tax_plus_exit_load(); def test_regular_and_direct_of_one_fund_count_as_the_same_fund()
def test_both_right_silences_the_pair()
```
- [ ] **Step 2 to 4:** Fail, implement, pass. **Step 5 (Claude):** commit.

### Task B8: Worth a look, and suggestions (packages 51, 52)

**Files:** Create `app/services/mira/{worth_a_look,suggest_buy,suggest_stop,suggest_record}.py`, `app/scripts/mira_replay.py`; tests. **Interfaces:** Consumes B2, B5, `score_card`, `portfolio_fit`, `screen`, `build_fund_overlap`, `run_whatif`, `exit_load_for`. Produces `worth_a_look(ctx) -> list[Look]` (at most three, screen k4), `pick_three(ctx, amount) -> Suggestion`, `should_stop(ctx, fund) -> Suggestion`, `sort_list(ctx, category, by)` (screen k5, no pick), `replay(db, from_year) -> ReplayReport`.

Fixed rules, version `s1`:
- **Switch off** (`flag_enabled(db, "mira_suggestions", account_id=user.id)`): facts and the standard line, nothing from this file.
- **Picks:** drop closed funds, funds younger than 3 years, under ₹500 crore, or a regular plan with a direct one. Score with `score_card`. Take off 1 point for every 10% overlap over 30%. Remove any that break the user's own limit or cannot fit the goal's date (no share funds for a goal under 3 years). Show three, fewer, or none. "Repay the loan" is a pick when the loan rate is above 9%.
- **No score** (debt, index, sector): rank by cost, then size, then smaller swings, and say so.
- **Stop:** needs two of: behind similar funds over 3 years, costs 0.5 points above the category middle, own limit crossed or within 2 points, goal within 2 years. Gentlest first: next SIP elsewhere, pause, switch, withdraw. Never for one day or one headline.
- Tax and exit load in rupees every time, and the user's own Journal note if there is one. Every suggestion is saved with its facts, then checked monthly.

- [ ] **Step 1: Failing tests**

```python
def test_switch_off_gives_facts_and_the_standard_line(); def test_customer_without_the_flag_never_sees_one()
def test_single_bad_day_is_never_stop(); def test_one_reason_is_not_enough()
def test_own_limit_is_never_broken(); def test_no_share_fund_for_a_goal_next_year()
def test_no_fund_fits_shows_none(); def test_unscored_kind_says_simple_rules()
def test_tax_and_exit_load_always_present(); def test_own_note_is_quoted()
def test_missing_cost_data_blocks_the_pick()               # costs not loaded for the month -> says so
def test_every_suggestion_is_saved_with_reasons_risks_and_rule_version()
def test_replay_uses_only_what_was_known_that_day()
```
- [ ] **Step 2 to 4:** Fail, implement, pass. **Step 5 (Claude):** run the replay on staging data, give the owner the result before testers see any suggestion, commit.

### Task B9: Free conversation (package 50)

**Files:** Create `app/services/mira/talk/{facts,prompt,check,converse}.py`; tests. **Interfaces:** Consumes A6 `guard`, A8 `ModelClient.reply`, B2 to B8. Produces `facts_at_login(db, user) -> FactSheet` (at most 40 short lines, each with owner, period and date; warmed into a model slot in the background), `converse(ctx, turn_in, sheet, on_step) -> list[Block]`, `check_reply(text, sheet) -> list[Problem]`.

Fixed rules: our code fetches the facts; the model never chooses a lookup. Figures show first, words after. Reply at most 90 words, in the user's language. The sheet has first names only, no PAN, folio, notes' text or news text (event titles are ours). A sentence is shown only after it passes. One retry, then an approved sentence. T3 writes the model's instructions in `talk/instructions.md`; Codex leaves the file with its headings.

- [ ] **Step 1: Failing tests** (with a fake model)

```python
def test_figure_not_in_the_sheet_is_refused(); def test_right_figure_wrong_owner_is_refused()   # "22.1% is Papa's"   [RF]
@pytest.mark.parametrize("text", ["Papa's money is safe", "take everything out", "guaranteed", "paisa safe hai"])
def test_unsafe_words(text): ...
def test_sum_the_model_did_itself_is_refused()
def test_two_failures_give_the_approved_sentence()                                               # [RF]
def test_figures_block_comes_before_the_words()
def test_worry_is_met_with_scale_and_the_users_own_note()     # screen k3
def test_mira_can_disagree_and_never_agrees_to_a_wrong_figure()
def test_model_off_gives_skill_answers_only()                                                     # [RF]
def test_new_data_refreshes_the_sheet()
```
- [ ] **Step 2 to 4:** Fail, implement, pass. **Step 5 (Claude):** commit.
