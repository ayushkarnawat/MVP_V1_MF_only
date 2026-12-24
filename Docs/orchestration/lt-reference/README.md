# Load times and stopped SIPs: reference kit

Throw-away code and pictures behind the "after" results in `2026-11-17-batch-a4-load-times-investigation-report.html`. **It shows what to build, it is not the build:** shortcuts, no tests, invented data only. Nothing here is imported by the app.

| Path | What it is | Used by |
|---|---|---|
| `patch_fe.py` | Small versions of LT-5, 9, 10, 11 and the two simpler PDF lists | F1, F5, test round |
| `PageSpeedPage.prototype.tsx` | The admin page in the picture, with invented rows | F3 |
| `img/` | The right-sized logos and login picture, ready to copy | F2, F5 |
| `pictures/` | Pictures the front end must match | F3, F5 |
| `lab/setup.sh, up.sh, seed.py, srv.py, web.py, worker.py` | Start the lab in WSL (`~/lt-harness`), invented family | test round |
| `lab/h_oafter.py, h_after2.py, be2.sh, be3.sh, idx.py` | Server fixes LT-1, 2, 4, 5, 6 switched on without changing the repo | test round |
| `lab/h_split.py, build2.sh` | LT-8 code split, build of both front ends | test round |
| `lab/cap2.py, cap3.py, cap4.py, pdf.py, cmp.py, lib.py` | Pictures, PDF timings, comparison | test round |
| `sip/gen.py, proto.py, test_sip_lab.py, test_big.py, cmp3.py, lab3.sh to lab5.sh` | The 28 SIP cases, the prototype and its run (set `STOP_AFTER_MISSED` to 3; `lab3.sh` does it) | S1, S2, test round |

The scripts hold paths of the old scratch folder; replace `/mnt/c/.../scratchpad` with this folder. `reportlab`, `pypdf` and `pikepdf` go into a folder of the lab (`pip install --target`), never into the project. The committed generator is `Docs/CAS Files/synthetic/gen_sips.py`.
