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
python train_checker.py --set D:/mira-work/practice.jsonl --seed 1 --model D:/mira-work/hing-roberta --out D:/mira-work/checker
python shrink.py --model D:/mira-work/checker --out D:/mira-work/checker-int8/model.onnx
python exam.py --exam D:/mira-work/exam.jsonl --address http://localhost:9001/classify --out D:/mira-work/exam-scores.json
python report.py --scores D:/mira-work/release-scores.json --out D:/mira-work/report.md
```

Create output directories before training/exporting. Each input JSONL row has `text`,
`skill`, `language` (`en`, `hi`, `hi-en`) and `source` (`public`, `tester`, `open_model`,
`pattern`, `claude`). Unknown skills/sources are refused. The rulebook's examples
become `pattern` rows. Near-copy removal normalizes case, punctuation and Unicode,
then removes practice rows at or above 85% character similarity. Only a count is printed.
The exam file is never modified. Use made-up files when checking these tools.

The exam address receives `POST {text, language}` and returns `{skill, asked}`.
Use an explicit local or staging evaluator adapter; this is not an authenticated
customer route. No real endpoint is called in tests. No question text, response text
or per-question result is printed or saved by the exam tool. Failures stop the run
with a generic error; they are not silently counted as correct answers. Scores
separate asked, answered and correct, grouped by language, skill and source.

Training runs on CPU: seed 1, six epochs, learning rate 0.00003, batch 32.
The short training command with just `--set` and `--seed` reads `hing-roberta/`
beside the practice file and writes `checker/` beside it; the longer form overrides those paths.
Export retains FP32 and INT8 copies for comparison. Quantization alone never passes a gate.
The quantized model's label mapping remains in the trained model's `config.json`;
deploy that configuration beside the ONNX artifact and tokenizer.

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
python -m app.scripts.mira_release back
```

`add` checks that the scores and artifact fingerprints match; it does not activate.
`activate` requires an active admin with approval permission and all six gates.
The last active release ID is retained in `test_scores._previous_release_id`, so
`back` follows activation order. No migration, setting or Dockerfile change is needed.
The app image's explicit COPY sources exclude this folder.
