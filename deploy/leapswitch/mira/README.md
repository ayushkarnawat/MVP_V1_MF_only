# Mira internal inference

These optional services use the existing `mira_internal` network. They expose no host ports, receive no app secrets, run as non-root users, and mount only the model folder read-only. They do not download models.

The owner supplies `/srv/data/mira-models/mira.gguf` and the folder `/srv/data/mira-models/checker/` offline. The GGUF SHA-256 must equal the one active `mira_model_releases` row, switched with `app.scripts.mira_release`. The backend reads that row on each question and hashes the local file before making a model request. A mismatch leaves the model off and records `unapproved_file`. Recreate the model service after changing its mounted file, before activating the release, so the process and file agree.

The checker is Hing-RoBERTa (L3Cube Pune, CC BY 4.0, credit needed) trained by us with `tools/mira-training`. Its folder holds `model.onnx`, `tokenizer.json` and `config.json`. `/health` returns the fingerprint of `model.onnx`. A missing or unusable file returns 503, which leaves patterns and clarification available. `/top3` returns each skill's share of all answers, not stretched to add up to 1, and in `outcome` the best answer that is not a skill (for example `not_in_domain`). No trained file is in this repo.

The model uses llama.cpp's internal completion endpoint, two slots and a 256 MB prompt cache. Jinja template helpers are enabled with `--jinja`; the web UI and logs are disabled. Pin the reviewed container digest when deploying. `mira_checker` and `mira_model` are independent existing feature flags. Both default off. A checker confidence of at least 0.95 executes alone; otherwise the model must pick from the checker's three choices. With no checker a model choice always needs a person to confirm it.

Only minimized question vocabulary, a page name and registry descriptions/examples enter inference. Known people, numbers, identifiers and unknown words are removed at the outbound boundary; amounts stay available to the local resolvers. Model replies are bounded and never supply the app's figures. Each request has a six-second deadline. Three failures open a circuit breaker for sixty seconds. Failures are recorded with fixed codes only.

Claude adds the daily 05:30 stop and 07:00 start/warm cron entries in IST, and the warm job catalog entry. Warm command inside the backend container: `python -m app.scripts.mira_warm`. No startup command or check in this packet was run against a real model on the laptop.
