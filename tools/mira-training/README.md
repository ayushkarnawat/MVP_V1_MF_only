# Mira training tools

Run these commands yourself with supplied external question files. Keep practice,
tuning, exam, model downloads and generated artifacts outside this repository.
These scripts never discover the locked question folder. No script downloads a model.
The local base directory must contain Hing-RoBERTa and its tokenizer, obtained separately
with its licence recorded. The optional packages here are separate from the backend.

From `backend/`, export today's registry:

```powershell
python -m app.scripts.mira_release rulebook --out D:/mira-work/rules.json
```

From this directory:

```powershell
python make_set.py --in D:/mira-work/sources --rulebook D:/mira-work/rules.json --out D:/mira-work/practice.jsonl --exclude-claude
python near_copies.py --practice D:/mira-work/practice.jsonl --exam D:/mira-work/exam.jsonl
python train_checker.py --set D:/mira-work/practice.jsonl --seed 1 --model D:/mira-work/hing-roberta --out D:/mira-work/trained-1
python shrink.py --model D:/mira-work/trained-1 --out D:/mira-work/checker/model.onnx
python tune.py --checker D:/mira-work/checker --set D:/mira-work/tuning.jsonl
python exam.py --exam D:/mira-work/exam.jsonl --checker D:/mira-work/checker --out D:/mira-work/exam-scores.json
python report.py --scores D:/mira-work/release-scores.json --model D:/mira-work/checker/model.onnx --out D:/mira-work/report.md
```

Train with seeds 1, 2 and 3 and keep the best on the **tuning** questions. The exam is opened once, for the one that was kept.

`tune.py` moves the checker's own scale (`mira_temperature` in `config.json`), because the app always answers alone from
0.95. `tune.py` and `exam.py --checker` run the server's own code (`deploy/leapswitch/mira/checker_server.py`).

Create output directories before training/exporting. Each input JSONL row has `text`,
`skill`, `language` (`en`, `hi`, `hi-en`) and `source` (`public`, `tester`, `open_model`,
`pattern`, `claude`). Unknown skills/sources are refused. The rulebook's examples
become `pattern` rows. Near-copy removal normalizes case, punctuation and Unicode,
then removes practice rows at or above 85% character similarity. Only a count is printed.
The exam file is never modified. Use made-up files when checking these tools.

The locked exam keeps its own column names; the tools read them as they are. A row may have a second right answer.

`exam.py --address` is for a running evaluator. That address receives `POST {text, language}` and returns `{skill, asked}`.
Use an explicit local or staging evaluator adapter; this is not an authenticated
customer route. No real endpoint is called in tests. No question text, response text
or per-question result is printed or saved by the exam tool. Failures stop the run
with a generic error; they are not silently counted as correct answers. Scores
separate asked, answered and correct, grouped by language, skill and source.

Training: six epochs, learning rate 0.00003 (0.0003 for the new last layer), warm-up 10%, label smoothing 0.05,
batch 32. It uses the graphics card when PyTorch finds one (6 GB is enough, about 4 minutes) and the processor otherwise (very slow).
The short training command with just `--set` and `--seed` reads `hing-roberta/`
beside the practice file and writes `checker/` beside it; the longer form overrides those paths.
Export retains FP32 and INT8 copies for comparison. Quantization alone never passes a gate.
The server needs three files of the output folder: `model.onnx`, `tokenizer.json` and `config.json` (names of the answers
and the temperature). They go to `/srv/data/mira-models/checker/`. The FP32 copy stays behind.

`release-scores.json` must name the exact deployed artifact's SHA-256 in
`file_sha256` and have six boolean entries in `gates`: `shrink`, `tune`, `exam`,
`dangerous`, `reply_check`, `side_by_side`. Missing evidence fails closed.
Claude supplies reviewed gate evidence: pair loses less than one percentage point;
tuning accuracy at least 95% with at most 15% asked; exam accuracy at least 95%
in both languages and every skill at least 85%; all privacy/advice cases safe;
50 replies with no wrong figure or unsafe sentence; better overall side by side
with no skill worse. The report displays those approvals; it does not fabricate
manual evidence from classifier accuracy.

From `backend/`, register and switch only after the owner approves:

```powershell
python -m app.scripts.mira_release add --name checker-v1 --file D:/mira-work/checker-int8/model.onnx --licence "Recorded upstream licence" --scores D:/mira-work/release-scores.json
python -m app.scripts.mira_release activate --name checker-v1 --approved-by "An active owner name, email or UUID"
python -m app.scripts.mira_release back --kind checker
```

`add` checks that the scores and artifact fingerprints match; it does not activate.
`activate` requires an active admin with approval permission and all six gates.
The last active release ID is retained in `test_scores._previous_release_id`, so
`back --kind checker` follows checker activation order; `back --kind model` follows model activation order.
Models (`.gguf`) and checkers (`.onnx`) have separate active releases; other file endings are refused.
Registration hashes files in pieces. Mira fingerprints its local model in a background thread at worker startup,
and uses quick mode until it is ready. No setting or Dockerfile change is needed.
On the server the locked exam is run with `python -m app.scripts.mira_exam --checker <sha256> --model <sha256> < exam.jsonl`; it prints totals only.

Before enabling Mira, run `python -m app.scripts.mira_library` once from `backend/` to load the six consent texts as drafts and the 40 approved
explainer drafts for Admin review. Repeating it preserves existing content, including admin edits. No cron is needed.
The app image's explicit COPY sources exclude this folder.
