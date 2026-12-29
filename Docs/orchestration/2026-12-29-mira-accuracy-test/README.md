# Mira accuracy test, 29 December 2026

Small files kept from the laptop test. The models and tools were deleted and can be downloaded again for free.

- `test.jsonl`: the 300 locked exam questions (fingerprint in `test.sha256`). Never train on these.
- `data72.py`: the 72 questions from 26 December.
- `train_open_clean.jsonl`: 3,418 practice questions written by Qwen3.5 4B (Apache 2.0). Safe to train on.
- `SPEC.md`: the 24 skills and what each one covers.
- `llm.py` tests a language model, `enc.py` trains the checker, `onnx_ck.py` shrinks it, `avg.py` scores the pair.
- `g_*.json`: the skill each language model chose. `training-scores.txt`: the training runs.

| Model file | SHA-256 |
|---|---|
| gemma-e4b.gguf | 85a896a047553e842f25297ee5b031d64ff30147d9c4af17b1e4b394cd1fab87 |
| q35-2b.gguf | aaf42c8b7c3cab2bf3d69c355048d4a0ee9973d48f16c731c0520ee914699223 |
| q35-4b.gguf | 00fe7986ff5f6b463e62455821146049db6f9313603938a70800d1fb69ef11a4 |
| q35-9b.gguf | 7e918aeca06c52bcb528ea6b04b4ec957e75ee8c0a73138854c0dfcf371ea429 |

Where they came from: Hugging Face `unsloth/Qwen3.5-4B-GGUF`, `unsloth/Qwen3.5-2B-GGUF`, `unsloth/Qwen3.5-9B-GGUF` (IQ4_XS) and `unsloth/gemma-4-E4B-it-GGUF`, run with llama.cpp b13721. The checkers started from `l3cube-pune/hing-roberta` (CC BY 4.0, credit needed) and `intfloat/multilingual-e5-small` (MIT).
