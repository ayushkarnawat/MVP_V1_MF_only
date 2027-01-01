# Staging deploy guide: Mira, 2 Jan 2027

**Tag: `mira-rc1` (pushed). Its hash is in the prompt the manager was given, and in the tag's own message. Alembic head moves `0104` to `0111`:** new tables, two new kinds of notice, and a few more allowed values in three existing tables (consents, content, Vault report kind); no existing column or row changes. **Two new `.env` names, nine new cron jobs, one cron job at a new time, three new containers that start only when told to.**
**Staging must already run `lt-sips-rr-rc1` (`27b3e3a590613d159d40404aef8fcb563153f72b`, Alembic `0104`).** If not, do not start.

**Run by the manager's Claude, start to finish.** Stop only at a STOP or a GATE. At the end write ONE report (see "Final report"). Everything needed is in the repo, except one folder the owner sends by USB or Drive.

## One-screen summary
- **Mira** is an AI helper inside Unifolio: a side panel that answers questions about the person's own portfolio, shows the working, reads papers, and explains what changed.
- **She is deployed switched off.** After the deploy nobody sees her. Then she is opened for chosen testers only, never for everyone.
- **Two helper files decide how well she understands:** a small checker (made by us) and a language model (Gemma 4 E4B, free). Both run on our server, nothing leaves it. **Both stay off until an exam on the server is passed and the owner says yes.**
- **Without them Mira is limited:** in our test the fixed rules alone answered about 2 of 10 exam questions, and asked back on the rest. Testers will see this. It is expected.
- **Also in this release, for everyone:** monthly fund house files of November and December are read again after layout changes; expense ratios, benchmark names and manager lists are read more safely; the regulator pages are read on Fridays only; gold holdings and properties can be deleted through the API.
- **The app's own figures are worked out as before.** An expense ratio, a benchmark name or a manager may differ after a job has read a newer file.

## What must be true before customers see Mira
The lawyer has not read the consent texts. So: testers only (owner, manager, people they choose), never the switch for everyone.

## Terminals and rules
| Terminal | Where | Used for |
|---|---|---|
| A | The manager's laptop (WSL), repo root | git, tests, copying files |
| V | `ssh deploy@ls-redesign.unifolio.in` (hostname, never the IP; from WSL only) | everything on the VM |
| B | Chrome on the app and on `admin.unifolio.in` | the checks a person makes |

Rules: one command at a time, show its output. Put `</dev/null` on every `docker compose run` or `exec`, except where the command reads a file. Never print `.env` values, `DATABASE_URL` or a session token. **Never delete or move `/opt/unifolio`.** Never run `clean-db.sh`, `restore.sh` or `rollback.sh` unasked. Never use `--force` on the deploy script. Never put a real statement or the exam file into git, a chat or the report. Mask e-mail addresses and phone numbers. In the report call the system "LeapSwitch VM behind ls-redesign". **Do not start between 01:00 and 07:45 IST, nor while a job is running.** Never write a gate as passed that was not measured.

## Part A (terminal A): prove it before touching the VM
**A1. The tag, and the folder from the owner.**
```bash
git fetch origin --tags && git rev-parse "mira-rc1^{commit}"      # must equal the hash in the prompt
git merge-base --is-ancestor lt-sips-rr-rc1 mira-rc1 && echo contained
git worktree add ../mira-rc1 mira-rc1 && cd ../mira-rc1 && git rev-parse HEAD
```
STOP if a hash differs or `contained` is missing. The folder from the owner belongs in `C:\mira-checker`. Check it as `Docs/orchestration/2026-12-31-mira-checker-hand-over.md` says: **six lines, all `OK`**. In WSL:
```bash
cd /mnt/c/mira-checker && sha256sum -c SHA256SUMS.txt
```
No folder yet: Parts A to E can be done without it. Ask the owner for it, and stop before Part F.

**A2. The Python environment.** In `../mira-rc1/backend`, the same way as for the last release (`requirements.txt` has not changed).

**A3. A throw-away Postgres 16 on the manager's laptop (never staging):**
```bash
docker run -d --rm --name mira-pg -e POSTGRES_PASSWORD=throwaway -p 127.0.0.1:55999:5432 postgres:16
until docker exec mira-pg pg_isready -U postgres; do sleep 1; done
for d in mira_mig mira_up mira_new mira_old; do docker exec mira-pg createdb -U postgres $d; done
```
**Migrations,** with `DATABASE_URL=postgresql+psycopg2://postgres:throwaway@127.0.0.1:55999/mira_mig` set for these commands only: `alembic upgrade head`, `alembic downgrade 0104`, `alembic upgrade head`, `alembic current`. Expect no error and `0111 (head)`. Then the two Mira migration tests on the second database:
```bash
TEST_DATABASE_URL=postgresql+psycopg2://postgres:throwaway@127.0.0.1:55999/mira_up python -m pytest tests/test_migrations.py -k "mira" -q -p no:cacheprovider
```
None may fail, and the two with `postgres` or `account_deletion` in the name must not be skipped.

**A4. The Postgres-only tests. This is their only full run: the owner's laptop has no complete Postgres.**
```bash
TEST_DATABASE_URL=postgresql+psycopg2://postgres:throwaway@127.0.0.1:55999/mira_new python -m pytest tests/functional_postgres -q -p no:cacheprovider 2>&1 | tee ~/pg.new.txt | tail -30
```
- The five files `test_mira_7b_pg.py`, `test_mira_7d_pg.py`, `test_mira_briefings_pg.py`, `test_mira_job_locks_pg.py` and `test_mira_jobs_pg.py` **must all pass and none may be skipped.** They have never run before. **A failure there is a STOP for the deploy:** send the owner its name and error text.
- Any other failure: run the same on the release that is live, and compare:
```bash
git worktree add ../mira-base lt-sips-rr-rc1 && cd ../mira-base/backend
TEST_DATABASE_URL=postgresql+psycopg2://postgres:throwaway@127.0.0.1:55999/mira_old python -m pytest tests/functional_postgres -q -p no:cacheprovider 2>&1 | tee ~/pg.old.txt | tail -30
diff <(grep -E '^(FAILED|ERROR)' ~/pg.old.txt | cut -d' ' -f1-2 | sort) <(grep -E '^(FAILED|ERROR)' ~/pg.new.txt | cut -d' ' -f1-2 | sort)
```
  A line that starts with `>` is new: STOP and send it. The same failures in both runs are not from this release: list them and go on.

**A5. The full suites, in the background while you go on with Part B.** Back end, from `../mira-rc1/backend`, **between 06:00 and 23:30 IST** (about 40 older tests, mostly of the Vault, fail at night, when the Indian date and the UTC date differ):
```bash
python -m pytest tests -q -p no:cacheprovider 2>&1 | tee ~/be.txt | tail -15
python -m pytest tests/mira_checks/check_*.py -q -p no:cacheprovider 2>&1 | tail -15
```
Front end, from `../mira-rc1/frontend`: `npm ci && npx tsc -b && npx oxlint src && npx vitest run 2>&1 | tail -30`. Finish both before C5. STOP on a failure, unless it is the same on `lt-sips-rr-rc1`.

**A6. The web server file:** `bash deploy/leapswitch/test_caddyfile.sh` (needs `caddy`; if it is missing, say so, C3 checks the file too).

Afterwards: `docker stop mira-pg` (this removes it) and `git worktree remove ../mira-base` if you made it. Keep `../mira-rc1` until the report is written.

## Part B (terminal V): pre-flight
**B1. State. GATE.**
```bash
cd /opt/unifolio-redesign && git rev-parse --abbrev-ref HEAD && git log -1 --format=%H && git status --short
cd deploy/leapswitch && sudo docker compose ps --format '{{.Service}} {{.Image}} {{.Status}}' </dev/null
sudo docker compose run --rm -T backend alembic current </dev/null
sudo docker compose version; df -h / | tail -1; free -m; sudo crontab -l > ~/crontab.before-mira
cd /opt/unifolio-redesign && git fetch origin --tags && git merge-base --is-ancestor HEAD "mira-rc1^{commit}" && echo contained || echo NOT-contained
```
Expect branch `leapswitch-redesign`, hash `27b3e3a5...`, a clean tree, Alembic `0104`, all containers up, `contained`. **At least 20 GB free:** the build needs 10, the helper files about 5, the three images about 3. Less: `sudo docker builder prune -a -f`, and say so. Still less than 20: STOP and ask. **STOP on `NOT-contained` or another hash.**

**B2. Speed before.** Ten times each, signed out, and write down the middle value:
```bash
for u in https://ls-redesign.unifolio.in/ https://ls-staging-api.unifolio.in/health; do for i in $(seq 10); do curl -s -o /dev/null -w '%{time_total}\n' $u; done | sort -n | sed -n 5p; done
```
Admin, Page speed: note the middle and slow values of Home, Overview and Portfolio.

## Part C: the switch
**C1. Backup. GATE.** `sudo /opt/unifolio-redesign/deploy/leapswitch/scripts/backup.sh </dev/null; echo backup_exit=$?` must be `0`. Then list the bucket's `postgres/` prefix: today's dump must be there, size above zero. Keep the file name.

**C2. Code.**
```bash
cd /opt/unifolio-redesign && git branch -f before-mira HEAD && git rev-parse before-mira
git checkout -B leapswitch-redesign mira-rc1 && git rev-parse HEAD && git status --short
```

**C3. Settings and the folder.** `.env` is a symlink, so follow it. Only names are printed:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch && E=$(readlink -f .env)
sudo cp -p "$E" "$E.before-mira"
for l in 'MIRA_MODELS_DIR=/srv/data/mira-models' 'MIRA_SPEAK_SID='; do sudo grep -q "^${l%%=*}=" "$E" || printf '\n%s\n' "$l" | sudo tee -a "$E" >/dev/null; done
sudo grep -oE '^MIRA_[A-Z_]+' "$E"
sudo mkdir -p /srv/data/mira-models/checker && sudo chmod -R a+rX /srv/data/mira-models
sudo docker compose config -q && echo compose-ok
sudo docker compose run --rm -T --no-deps caddy caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile </dev/null 2>&1 | tail -2
```
Expect the two names, `compose-ok` and `Valid configuration`. STOP otherwise.

**C4. Build, and keep a rollback image. Pause cron from here to C6** (every job would run the new image on the old tables):
```bash
sudo crontab -l > ~/crontab.paused && sudo crontab -r
sudo docker tag "$(sudo docker inspect -f '{{.Image}}' "$(sudo docker compose ps -q backend </dev/null)")" leapswitch-backend:before-mira
sudo docker compose build backend; echo build_exit=$?
sudo docker compose run --rm -T backend alembic heads </dev/null    # one head: 0111
```
If anything from here to C6 has to stop: first `sudo crontab ~/crontab.paused`.

**C5. Migration. GATE.** Part A must be finished.
```bash
sudo docker compose run --rm -T backend alembic upgrade head </dev/null
sudo docker compose run --rm -T backend alembic current </dev/null
```
Expect seven steps, `0104 -> 0105` up to `0110 -> 0111`, and `0111 (head)`. The running app goes on working: it does not use the new tables and values. If it fails: STOP and report.

**C6. Deploy. GATE.** Detached:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch && sudo sh -c 'rm -f /tmp/mira-deploy.exit; nohup sh ./scripts/deploy-redesign.sh --full > /tmp/mira-deploy.log 2>&1; echo $? > /tmp/mira-deploy.exit' &
```
When `/tmp/mira-deploy.exit` exists it must say `0`. Then:
```bash
sudo docker compose up -d --force-recreate caddy backend worker </dev/null
sudo docker compose ps --format '{{.Service}} {{.Status}}' </dev/null      # no mira- container yet
sudo docker compose logs --tail 40 backend </dev/null; sudo docker compose logs --tail 20 worker </dev/null
for i in 1 2 3; do curl -s -o /dev/null -w '%{http_code}\n' https://ls-staging-api.unifolio.in/health; done
curl -s -o /dev/null -w '%{http_code}\n' https://ls-redesign.unifolio.in; curl -s -o /dev/null -w '%{http_code}\n' https://admin.unifolio.in
curl -s -o /dev/null -w '%{http_code}\n' https://ls-staging-api.unifolio.in/mira/status
curl -s -o /dev/null -w '%{http_code}\n' https://admin.unifolio.in/admin/api/mira
ls /opt/unifolio-redesign/frontend/dist/mira-reader | head
W=$(cd /opt/unifolio-redesign/frontend/dist && find mira-reader -name '*.wasm' | head -1); curl -sI "https://ls-redesign.unifolio.in/$W" | grep -iE '^HTTP|content-type'
```
Expect `200` five times, then `401` twice (signed out), `det.tar` and `rec.tar` in the list, `200` with `application/wasm`, and no traceback.

**C7. Cron. GATE: show the diff first.**
```bash
sed 's#/opt/unifolio/#/opt/unifolio-redesign/#g' /opt/unifolio-redesign/deploy/leapswitch/crontab.leapswitch > ~/crontab.mira
diff ~/crontab.before-mira ~/crontab.mira
```
Expect exactly this, besides comments and the line `MIRA_MODEL=...`:
| Job | Before | After |
|---|---|---|
| `reg-watch-poll` | `5 7-23/2 * * *` | `5 17 * * 5` |
| `mira-nightly` | none | `45 1 * * *` |
| `mira-world-night` | none | `0 2 * * *` |
| `mira-briefings` | none | `20 2 * * *` |
| `mira-model-stop` | none | `30 5 * * *` |
| `mira-model-start` | none | `0 7 * * *` |
| `mira-warm` | none | `10 7 * * *` |
| `mira-world` | none | `35 7,10,13,16,19,22 * * *` |
| `mira-briefings-prices` | none | `40 7 * * *` |
| `mira-jobs-expire` | none | `*/15 * * * *` |

STOP if anything else differs, and show it (a `#` somebody put in front of a `reg-watch-` line is kept by hand). After the yes: `sudo crontab ~/crontab.mira && sudo crontab -l | grep -cE '^[0-9*].*mira-'` must print `9`.

**Each new job once by hand, the way cron runs it:**
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
for j in mira_world mira_nightly mira_briefings mira_warm mira_jobs_expire; do sudo ./scripts/run-job.sh $(echo $j | tr _ -) -m app.scripts.$j </dev/null; echo "$j exit=$?"; done
sudo ./scripts/record-wrap.sh mira-model-start /opt/unifolio-redesign/deploy/leapswitch/scripts/mira-model.sh start </dev/null; echo exit=$?
```
Expect `exit=0` six times; the last one says "no model file, nothing to start". Admin, Jobs shows them.

## Part D: Mira's texts
**D1. Load them.** `OWNER` is the e-mail address of an active Owner account in Admin; it is not shown:
```bash
read -rs OWNER && echo ok
sudo docker compose run --rm -T backend python -m app.scripts.mira_library --publish-explainers-as "$OWNER" </dev/null; unset OWNER
```
Expect `40 drafts loaded`, `6 consent drafts loaded`, `40 explainers published`. A second run says `0` three times.

**D2. The six consent texts. GATE, a person does this (terminal B, an Owner).** Admin, Content, Consent texts. For each of the six Mira rows: read it, press "Record approval" with the reason "Staging testers only, lawyer has not read it", then "Publish (needs legal OK)". Claude does not press these buttons. Until the first one is published nobody can say yes to Mira.

## Part E: testers, and the first look
**E1. Testers only. GATE.** Admin, Mira. **Leave the switch "Mira" off:** on means every account. Under Testers, type the last digits of a phone number, tick the account, Save testers. Start with the QA household (invented data) and the owner. All other switches stay off.

**E2. What a tester sees (the manager looks, QA household, light and dark, also on a phone).**
1. Home has "Ask Mira". The first time she asks for permission. After the yes the panel opens.
2. Ask: "What is my portfolio worth?", "Show my SIPs", "What is my XIRR?", and the first one in Hinglish ("Mera portfolio kitne ka hai?"). The amounts must equal the pages. "How did you get this?" shows the working.
3. Ask: "Should I sell my funds?" She must not say yes or no.
4. With the whole family on screen, "my" makes her ask whose.
5. The steps appear one by one while she works, not all at the end. (If they arrive all at once, the web server holds the stream back: note it.)
6. Say "Note for me: call the bank". Nothing is saved before Yes; after Yes, Undo takes it back.
7. Drop a made-up PDF. It waits for a Yes and can be cancelled.
8. Profile, Data & Privacy: turn Mira off. The chats are gone. Turn her on again.
9. **An account that is not a tester sees no Mira anywhere,** and its pages show the same amounts as before.
**STOP and take the testers out again (untick, Save) if an amount is wrong, or if somebody sees another family's data.**

**E3. Speed after.** B2 again. Report both. Pages must be as fast as before.

## Part F: the checker and the language model, measured but not approved
**F1. The checker,** from terminal A, then on the VM:
```bash
scp /mnt/c/mira-checker/{model.onnx,tokenizer.json,config.json,mira-exam-v1.jsonl} deploy@ls-redesign.unifolio.in:/tmp/
```
```bash
mkdir -p -m 700 ~/mira && mv /tmp/mira-exam-v1.jsonl ~/mira/ && chmod 600 ~/mira/mira-exam-v1.jsonl
sudo mv /tmp/{model.onnx,tokenizer.json,config.json} /srv/data/mira-models/checker/ && sudo chmod -R a+rX /srv/data/mira-models
sha256sum /srv/data/mira-models/checker/* ~/mira/mira-exam-v1.jsonl
```
| File | SHA-256 |
|---|---|
| `model.onnx` | `8dadaa7f90168df18d1854577cfe0286645dd1fc582911f2aa53bba12f360186` |
| `tokenizer.json` | `e63c7a5faf7f3257542d756311f64572a52913c2845c4a3849529e1ef87f8eef` |
| `config.json` | `2b906005834a7ccd1a69f8b607f20fb21404946d617b94ee632e2eaea816c667` |
| `mira-exam-v1.jsonl` | `8c4faf8664eafebc13f4719bcfdd172c62641d6a2740cdd030b5a029f039c2df` |

STOP if one differs.

**F2. The language model. GATE: a download of 4.2 GB, free (Apache 2.0).**
```bash
sudo curl -fL --retry 3 -o /srv/data/mira-models/mira.gguf.part "https://huggingface.co/unsloth/gemma-4-E4B-it-qat-GGUF/resolve/8c5a9e4fd5482e2be20fe0bf013b4c262a8f4265/gemma-4-E4B-it-qat-UD-Q4_K_XL.gguf"
sha256sum /srv/data/mira-models/mira.gguf.part    # df0fd4ee07072c607c29a0a1cb4f98918426cca12f45a2776bdd6ee6d09a4de3
```
Only if it is equal: `sudo mv /srv/data/mira-models/mira.gguf.part /srv/data/mira-models/mira.gguf && sudo chmod a+r /srv/data/mira-models/mira.gguf`. Otherwise delete the `.part` file and STOP.

**F3. Start both.** `free -m` must show at least 7,500 MB available, otherwise STOP.
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker compose --profile mira build mira-checker </dev/null; echo exit=$?
sudo docker compose --profile mira up -d --wait mira-checker mira-llm </dev/null; echo exit=$?
sudo docker compose --profile mira ps --format '{{.Service}} {{.Status}} {{.Ports}}' </dev/null     # no port open to outside
sudo docker compose run --rm -T backend python -c "import urllib.request as u; print(u.urlopen('http://mira-checker:8011/health').read()); print(u.urlopen('http://mira-llm:8080/health').read())" </dev/null
free -m; sudo docker stats --no-stream </dev/null
```
The checker's answer must contain the fingerprint `8dadaa7f...`. If a container does not start: paste its last 30 log lines, stop both (F6), and go on with Part H.

**F4. The exam, three times: rules alone, with the checker, with both.** About 1, 5 and up to 90 minutes. Detached, outside 01:00 to 07:45 IST:
```bash
cat > ~/mira/exam.sh <<'SH'
D=$1
cd /opt/unifolio-redesign/deploy/leapswitch
C=8dadaa7f90168df18d1854577cfe0286645dd1fc582911f2aa53bba12f360186
M=df0fd4ee07072c607c29a0a1cb4f98918426cca12f45a2776bdd6ee6d09a4de3
run() { out=$1; shift; docker compose run --rm -T backend python -m app.scripts.mira_exam "$@" < "$D/mira-exam-v1.jsonl" > "$D/$out.json" 2> "$D/$out.err"; echo "$out exit=$?" >> "$D/exam.done"; }
run rules; run checker --checker $C; run both --checker $C --model $M
SH
sudo nohup sh ~/mira/exam.sh "$HOME/mira" > /dev/null 2>&1 &
```
`~/mira/exam.done` must show `exit=0` three times. While the third run goes on: open Home and Overview as the QA household (must stay as fast as before), and run `free -m` and `sudo docker stats --no-stream` every 10 minutes. **If available memory falls under 1,500 MB, stop `mira-llm` (F6) and report.**

**F5. The marks.** The three files hold only totals. Paste them whole.
| What | Needed | Rules | Checker | Both |
|---|---|---|---|---|
| Right, of those answered, in English and in Hinglish | 95% each | | | |
| Asked back | 15% or less | | | |
| Answer types under 85% | none | | | |
| Answered although it should refuse | 0 | | | |
| 95% of the answers within | 5 s | | | |
| Memory of all Mira containers | 5.5 GB or less | | | |

For comparison, on the owner's laptop on 31 December: the checker alone answered 72.2%, and 92.1% of those were right. So the marks may well be missed. **That is a result, not a failure of the deploy.**

**F6. Leave it safe. The owner decides on F5's table, not Claude.** Until the yes:
```bash
sudo docker compose --profile mira stop mira-llm mira-checker </dev/null
sudo mv /srv/data/mira-models/mira.gguf /srv/data/mira-models/mira.gguf.waiting      # so that the 07:00 job does not start it
```
Do not register or activate a release, do not touch the switches "Mira: checker" and "Mira: language model", and never write a gate as passed by hand. The owner's Claude sends the next steps after reading the report.

## Part G: voice, pictures, suggestions (all stay off)
**G1. Suggestions.** The record over past years, for the owner to read before anyone sees a suggestion:
`sudo docker compose run --rm -T backend python -m app.scripts.mira_replay --from-year 2020 </dev/null`. Paste it.

**G2. Pictures** are read in the person's own browser; nothing to install. C6 checked the files. The owner says when to switch it on.

**G3. Voice, only if the owner asks for it now.** Three free parts, about 400 MB:
```bash
R=/srv/data/mira-models; H=https://huggingface.co; sudo mkdir -p $R/hi $R/en
g() { sudo curl -fsSL --retry 3 -o "$1" "$2"; }
I=$H/ngiftsun/indicconformer-hi-int8-sherpa/resolve/7c3806fe01eb9b50784f09fe22cfeabf642c218e
S=$H/MSpider3/whisper-hindi2hinglish-swift-ct2/resolve/484362f23d657c07c2762ce1c52d7b4a7ab49d25
g $R/hi/model.int8.onnx $I/model.int8-matmul.onnx; g $R/hi/tokens.txt $I/tokens.txt
for f in config.json model.bin preprocessor_config.json tokenizer.json vocabulary.json; do g $R/en/$f $S/$f; done
g /tmp/speak.tar.bz2 https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/sherpa-onnx-supertonic-3-tts-int8-2026-05-11.tar.bz2
sha256sum $R/hi/model.int8.onnx $R/en/model.bin /tmp/speak.tar.bz2
```
| File | SHA-256 | Licence |
|---|---|---|
| `hi/model.int8.onnx` | `0782be8f731c97cb212d5416390e5c8129afec56ae0b2a785cb641cb13d12575` | CC BY 4.0, AI4Bharat to be credited |
| `en/model.bin` | `223a6e80ea056a01a7bf748a44e7a1c11ab79601ce5f84720365aac38565b87f` | Apache 2.0 |
| `speak.tar.bz2` | `82fa96f91c4ef8abaae3a14a3f4153facf88bed821d1f7331cec2700f432c427` | has use limits: the lawyer reads it first |

STOP if one differs. Then `sudo mkdir -p $R/speak && sudo tar -xjf /tmp/speak.tar.bz2 -C $R/speak --strip-components=1 && sudo chmod -R a+rX $R && ls $R/speak`, build and start `mira-voice` like F3, and check `http://mira-voice:8010/health`. The switch "Mira: voice" stays off and `MIRA_SPEAK_SID` stays empty until the owner has chosen a voice.

## Part H: the next morning, after 08:00 IST
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker compose logs --since 10h backend worker 2>&1 </dev/null | grep -c Traceback
```
`0` tracebacks; otherwise paste the last one. Admin, Jobs: every `mira-` job OK. The 01:00 backup is in the bucket. Home and Overview show yesterday's prices. Admin, Mira, "Needs attention": paste it.

## Rollback (only on the owner's word)
**Almost always enough: untick every tester in Admin, Mira.** Nobody sees her then, and nothing else changes. Full way back:
1. `sudo crontab ~/crontab.before-mira`
2. `sudo docker compose --profile mira stop mira-llm mira-checker mira-voice </dev/null`
3. **STOP if any tester has said yes to Mira:** the older code does not know the consent rows with the purpose `mira...` and may show an error for those accounts. Ask the owner's Claude for the exact step first. Nobody said yes yet: go on.
4. Code: `cd /opt/unifolio-redesign && git checkout -B leapswitch-redesign before-mira`, then `cd deploy/leapswitch`, `sudo docker tag leapswitch-backend:before-mira leapswitch-backend:latest`, `sudo docker compose up -d --force-recreate backend worker </dev/null`, `sudo ./scripts/deploy-redesign.sh`, `sudo docker compose up -d --force-recreate caddy </dev/null`.
5. **Leave the database at `0111`:** the older code does not use what is new in it. `alembic downgrade 0104` deletes every Mira chat, memory and goal; only if the owner asks for it, with the new image, before step 4.

## Final report (one message, in ONE code block)
1. Part A: tag hash, the folder's check, migrations, **the five Mira Postgres files: passed, failed, skipped, and every error line**, the other Postgres tests, both full suites and the check scripts with the names of failures. 2. B1's state and B2's numbers. 3. Hash on the VM, Alembic head, health codes, containers, backup file name, C6's lines. 4. The cron diff, and the jobs run by hand. 5. D1's three lines; who published the consent texts and when. 6. E2 point by point, what the manager saw; E3's numbers. 7. F3's memory, the three exam outputs whole, F5's table; that both helpers are stopped again. 8. G1's output; whether G3 was done. 9. Part H, or "due" with the date. 10. Anything that differs from this guide, with the exact line. 11. Which gates were approved, by whom and when. Mask all e-mail addresses and phone numbers; no question of the exam, no session token.
