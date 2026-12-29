# Server speed test, staging, 29 December 2026, 13:19 to 13:40 IST

AMD EPYC-Milan, 4 vCPU (avx2, no avx512), 16 GB. Memory available: 13,266 MB before, 13,277 MB after. Run by the manager from `2026-12-29-mira-speed-test-prompt.txt`.

| | Qwen 4B, 2 cores | Qwen 4B, 3 cores | Qwen 2B, 2 cores | Gemma E4B, 2 cores |
|---|---|---|---|---|
| Sorted right, EN of 25 / HI of 26 | 25 / 24 | 25 / 24 | 23 / 21 | 24 / 25 |
| Sorting: middle / slowest 5% / worst (s) | 4.27 / 4.76 / 4.84 | 3.26 / 4.97 / 5.11 | 1.72 / 2.02 / 2.11 | 4.54 / 5.38 / 8.44 |
| First question after start (s) | 64.6 | 43.8 | 25.0 | 47.6 |
| Reading, word-pieces a second | 19 | 28 | 49 | 26 |
| Replies: first word, 1st / 2nd / 3rd (s) | 52.0 / 5.6 / 4.6 | 42.1 / 4.7 / 3.9 | 20.1 / 2.2 / 1.7 | 34.1 / 1.1 / 1.3 |
| Replies: finished, 1st / 2nd / 3rd (s) | 61.9 / 13.6 / 14.1 | 52.1 / 10.8 / 9.8 | 24.5 / 4.5 / 9.1 | 52.4 / 8.3 / 8.5 |
| Writing, word-pieces a second | 5.7 to 6.2 | 8.3 to 8.5 | 12.9 to 13.8 | 5.1 to 5.6 |
| Two at once (s) | 7.4, 12.9 | 5.7, 9.7 | 3.1, 3.2 | 7.4, 11.0 |
| App while testing, middle (0.058 s before) | 0.018 | 0.024 | 0.019 | 0.029 |
| Lowest free memory (MB) | 10,771 | 10,527 | 11,702 | 10,104 |
| Memory peak (GB; may include file cache) | 4.72, at limit | 2.85 | 2.39 | 6.08, at limit |

Setup note: the server lacks `libgomp.so.1`. The Mira container image must include it.
