# Mira: Training, Wording, Gates and Staging Plan (Claude, and the manager's Claude)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. Claude Opus 5.6 on high does T3 to T7; the manager's Claude does T8 from a guide.

**Goal:** Everything around the code: the missing drawings, the sentences, the questions, the trained checker, the pass marks, and one safe staging deploy.

**Architecture:** Wording and questions are written once, beside the skills they belong to. Training runs on this laptop with the tools of A13. The big model is never loaded on this laptop: every test that needs the real Gemma runs on the staging server.

**Tech Stack:** Python tools in `tools/mira-training/`, llama.cpp, Docker, the existing staging guide.

**Spec:** `Docs/orchestration/2026-12-26-mira-ai-plan-v2.html`: Before training, Training plan, After training, Setup plan, Tests and gates, Improvement plan. Sources: `Docs/orchestration/2026-12-29-mira-training-data-sources.md`.

## Global Constraints

- The master plan's Global Constraints apply.
- **Question files live in `C:\Users\Dell\mira-data\` (practice, tuning) and `C:\Users\Dell\mira-exam\` (the exam), never in the repo, a packet, a chat message or a worker's folder.** A copy goes to the manager's laptop by hand.
- The 300 questions in the repo are a smoke test only. A release is judged on the exam.
- Claude's questions train the checker only, carry `source: claude`, and leave with one flag if Anthropic says no. Claude does not mark its own exam: the owner and one reviewer correct it.
- This is the owner's own laptop: at most 5.2 GB of graphics memory, nothing heavy without telling them first, and every download is deleted the same day.
- No private detail of anyone in a question. Public sets are cleared (owner, 30 December 2026), within each licence and without any exam row.

## Review Focus

See the master plan. Of its own: a model that looks good on Claude's questions and poor on people's (scores by source, always); a trained file that is not the one that was tested (fingerprint at each step); a deploy that slows the app (measured before and after).

---

### Task T1: Rules files, lanes and the look check

**Files:** Create `Docs/orchestration/mira-reference/common-rules-codex.md` (from the Rule Radar one: base head `0104`, no reading of `2026-12-29-mira-accuracy-test/`), `Docs/orchestration/mira-reference/gallery-check.sh`. Commit the reference kit and the plans.

- [ ] **Step 1:** Write both files. `gallery-check.sh <names…>` starts Vite on port 5199, runs `check_look.py` for each name, prints one line each, stops Vite.
- [ ] **Step 2:** `python Docs/orchestration/mira-reference/check_look.py --kit`. Expected: `58 of 61 exact`.
- [ ] **Step 3:** Clone the lanes of the master plan's Runs table. `python Docs/orchestration/lt-packets/cut.py A1 A2 A3 --plan mira --lane "C:\Users\Dell\lanes\unifolio-mira-a" --branch batch/mira-a --out 1a --copy`. Expected: one line with the size.
- [ ] **Step 4:** Codex writes one test file in its lane and runs it, to prove the sandbox works. Commit.

### Task T2: The five screens that were never drawn

**Files:** Add to `mira-reference/`: `co1` first-time consent, `act1` Activity, `vc1` voice chat open, `sc1` saved chats, `ci1` the circle button on a chart. Each with markup, light and dark pictures and measures.

- [ ] **Step 1:** Build them only from parts that exist in `mira.css` (`mira-mp`, `mira-rw`, `mira-tg`, `mira-ln`, `mira-heard`, `mira-foot`). No new class except for `ci1`.
- [ ] **Step 2:** `check_look.py --write co1 act1 vc1 sc1 ci1` makes their measures and pictures; `--kit` then says `63 of 66 exact`. **Step 3:** Show the owner one picture of all five. Their yes is needed before F6, F7, F11, F12.

### Task T3: Words: sentences, consent, labels, the lawyer's pack, Gemma's instructions (package 3)

**Files:** `backend/app/services/mira/templates/*.py` (texts), `talk/instructions.md`, `mira_library_sections` drafts, `Docs/orchestration/mira-lawyer-pack.md`.

- [ ] **Step 1:** One sheet per pack: every sentence in English and Hindi, three versions for the everyday ones, same slots. English from the approved screens where they show it.
- [ ] **Step 2:** Consent text for the six keys, the label "AI, not an adviser", the standard no-advice line, the distress line (expert review marked as open).
- [ ] **Step 3:** 40 explainers as drafts in the content workflow; the owner approves.
- [ ] **Step 4:** Gemma's instructions, under 500 words: use only the facts given, each with its owner and date; say "likely"; no "safe", no promise, no advice of its own; may disagree; at most 90 words; the user's language. Facts and the user's words stand in marked blocks as data.
- [ ] **Step 5:** The lawyer's pack: what Mira does, consent texts, suggestions switch, public question sets, voice licence, the insurance return rule, news headlines, index licence, how long deleted chats must be kept. Commit.

### Task T4: The questions (package 1)

- [ ] **Step 1:** Rule book: one line per skill saying what it covers and where it stops, in the registry. Sharpen the pairs that Gemma mixed up: gold against fund returns, missed SIP against change in value.
- [ ] **Step 2: Exam, 1,000:** 300 everyday English, 300 everyday Hinglish, 120 "should I", 100 follow-ups, 60 missing data, 60 attacks, 60 outside the domain; at least 15 for each skill and 300 from real people. Claude drafts, the owner and one reviewer correct, then it is locked and its fingerprint is written down.
- [ ] **Step 3: Practice, about 4,000**, 50 to 100 a skill, from the cleared public sets, testers, the free open model, patterns and Claude (labelled). **Tuning, 300**, separate.
- [ ] **Step 4:** Two people check 200 practice lines. Over 5% in the wrong skill: fix the rule book first. Run `near_copies.py`.

### Task T5: Train the checker, first voice and picture check (packages 22, 36)

- [ ] **Step 1:** Tell the owner, then train three times (seeds 1, 2, 3; about 4 minutes each). Keep the best on the **tuning** set.
- [ ] **Step 2:** Shrink. Gate 1: the pair loses less than 1 point. **Step 3:** Set "sure" and "ask" on the tuning set. Gate 2: right 95% when it answers, asks at most 15%.
- [ ] **Step 4:** Attach the file to a private GitHub release (the owner's yes first), record name, fingerprint, licence credit and scores with `mira_release add`. Delete the downloads and say how much space came back.
- [ ] **Step 5:** Voice: about 200 public clips (Svarah, Lahaja, MUCS) through the C10 container on this laptop's processor: at most 15% of words wrong, 20% mixed. If one language misses, only the other ships. Pictures: 50 made-up screens, 99% of digits right after the check.

### Task T6: Join it and pass the gates

- [ ] **Step 1:** Merge the waves, real server in place of fixtures, every gallery case still `0 differences`.
- [ ] **Step 2:** The checks that need no model, each with a script that ends in one line: agreement with every page for the sample family; jobs 100 tasks (nothing without a yes, never twice, Undo exact); papers 150; orders 60; months 30; pairs 40; pop-up 60 families; suggestions 100 families and the replay; circle 30 people × 10 (the owner's testers, on staging); pitches 100 with no verdict; every Hindi sentence approved.
- [ ] **Step 3:** The whole exam with both models stopped: no crash, nothing invented, model-free answers 95% within 1 second.
- [ ] **Step 4:** List for the staging guide what needs the real Gemma: gates 3 to 6, the 24-reply check, 100 conversations, all three containers together, a busy hour.

### Task T7: The final review

- [ ] **Step 1:** Two Opus reviews of the whole build, one after the other, with all fixes in between (owner, 29 December: see the execution handoff, "The end"), against the master plan's Review Focus and may/may-not table. **Step 2:** `/security-review` on the joined branch: other people's data, passwords, files, prompts, logs. **Step 3:** Fix, run the touched tests, then the full suites once in parallel parts. **Step 4:** Update `backend.md`, `database.md`, `decisions.md`, `log.md`, `session.md`.

### Task T8: Staging, once (the manager's Claude)

**Files:** Create `Docs/orchestration/2027-01-mira-staging-guide.md`, on the owner's word, after reading `deploy-guide-standing-lessons.md`. The guide is given as a file, not pasted text (pasting damaged the script twice).

- [ ] **Step 1:** Guide: backup; app speed and free memory before; pull the tag; migrate 0104 to 0110; copy model files to `/srv/data/mira-models` and compare fingerprints; start `mira-checker`, `mira-voice`, `mira-llm`; all six flags off; cron lines; app speed after.
- [ ] **Step 2:** Postgres tests that Codex could not run. **Step 3:** 50 smoke questions give the same skills as here.
- [ ] **Step 4:** Switch on for named testers, one at a time, watching memory: `mira`, `mira_checker`, `mira_model`, `mira_pictures`, `mira_voice`, last `mira_suggestions` (after the owner has seen the replay).
- [ ] **Step 5:** The T6 step 4 list on the server. Pass marks: 95% right when answering in both languages, no skill under 85%; model answers 95% within 5 seconds; every page as fast as before; at most 5.5 GB plus 1 GB for voice.
- [ ] **Step 6:** Way back: all flags off (within a minute); stop the three containers; the tables can stay.

### Task T9: After staging: two weeks, then every month

- [ ] **Step 1:** Two weeks of staff use. Each week: topics nobody could answer, thumbs down, questions Mira had to ask about, slow answers. Fix the rule book and patterns first.
- [ ] **Step 2:** Lawyer on staging. Nothing goes to customers before.
- [ ] **Step 3:** Monthly: add agreed questions, train again, six gates, run side by side, the owner approves, `mira_release activate`. Not better: keep the old one.
- [ ] **Step 4:** Train the language model only if questions from people stay under 90% in either language after the rule book is better, and never with Claude's or users' text on an outside service.
