# Mira: handing over the checker file

Owner's choice, 31 December 2026: the trained checker (version 3) goes to the manager's laptop by USB or Drive. It is **not** uploaded to GitHub, because the repository is public. These are the hand-over steps only; the steps on the server are in `2027-01-02-staging-deploy-guide-mira.md`.

## On the owner's laptop

1. Copy the whole folder `C:\Users\Dell\mira-data\checker` (7 files, about 297 MB). Since 2 January 2027 it also holds the locked exam, `mira-exam-v1.jsonl`, which the manager needs to measure Mira on the server. Nothing else from `mira-data`.
2. USB: copy the folder to the stick. Drive: upload the folder and share it **only with the manager's address**, not with "anyone with the link".
3. Keep the original on this laptop.

## On the manager's laptop

1. Copy the folder to `C:\mira-checker`, outside the code folder, so it can never be committed.
2. Check all files in PowerShell. Every line must say `OK`:

```powershell
Get-Content C:\mira-checker\SHA256SUMS.txt | ForEach-Object { $h,$n = $_ -split '\s+\*?',2; $f = (Get-FileHash "C:\mira-checker\$n" -Algorithm SHA256).Hash; if ($f -eq $h) { "OK $n" } else { "WRONG $n" } }
```

3. `WRONG` or a missing file: copy again. Never use a file that says `WRONG`.
4. The exam file is never committed, pasted into a chat or given to another AI tool: questions that were seen no longer measure anything.
5. If Drive was used, delete the folder there after the check.

## Fingerprints (SHA-256)

Compare `model.onnx` with this list too, not only with the file in the folder.

| File | SHA-256 |
|---|---|
| `config.json` | `2b906005834a7ccd1a69f8b607f20fb21404946d617b94ee632e2eaea816c667` |
| `model.onnx` | `8dadaa7f90168df18d1854577cfe0286645dd1fc582911f2aa53bba12f360186` |
| `special_tokens_map.json` | `66715ae6a0dd4aff4fe228bcaaccac6e52c83fd0ba80992c2be7d0e43b362307` |
| `tokenizer.json` | `e63c7a5faf7f3257542d756311f64572a52913c2845c4a3849529e1ef87f8eef` |
| `mira-exam-v1.jsonl` | `8c4faf8664eafebc13f4719bcfdd172c62641d6a2740cdd030b5a029f039c2df` |
| `tokenizer_config.json` | `0a1978730252b5bc744a7586c48a4319f87c22b6f15a5af878cdec29c4b60af9` |

Base model: Hing-RoBERTa by L3Cube Pune, CC BY 4.0, trained further by us.
