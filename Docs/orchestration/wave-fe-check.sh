#!/usr/bin/env bash
# Frontend checks for the 2026 waves, one mirror per lane, so four lanes can run at once.
#
#   wsl.exe -d Ubuntu -- bash "/mnt/d/Unifolio code/Docs/orchestration/wave-fe-check.sh" <lane> test <paths under src/>
#   ... <lane> types      (tsc -b)
#   ... <lane> lint       (oxlint)
#   ... <lane> build
#
# <lane> is one of:
#   b | c | a | l | m1     -> the orchestrator's batch worktrees (m1: the merged M1 candidate) (/mnt/d/unifolio-b-journey, -c-hygiene, ...)
#   ag-<name>               -> a Gemini clone at C:\Users\Ayush\ag-<name>  (/mnt/c/Users/Ayush/ag-<name>)
#
# Why a mirror: the Windows folders have no usable node_modules (installed ones carry Linux binaries) and running
# from /mnt is about ten times slower. The mirror is ~/cr6-fe-<lane>; its node_modules is hard-linked once from
# ~/cr6-fe (no extra disk). Edit in the lane's own folder only; this script just mirrors it and runs the tool.
set -euo pipefail

# Where the lane worktrees and the Antigravity clones live, as WSL paths. Defaults are the first laptop's
# (D:\unifolio-* and C:\Users\Ayush\ag-*); on another machine export these before calling the script, e.g.
#   export UNIFOLIO_WT_ROOT=/mnt/d  UNIFOLIO_AG_ROOT=/mnt/c/Users/<windows-user>
WT="${UNIFOLIO_WT_ROOT:-/mnt/d}"
AG="${UNIFOLIO_AG_ROOT:-/mnt/c/Users/Ayush}"

lane="${1:?lane (b, c, a, l or ag-<name>)}"
mode="${2:?mode (test, types, lint, build)}"
shift 2 || true

case "$lane" in
  gre) SRC="$WT/unifolio-gre/frontend" ;;   # the base itself
  gre-*) SRC="$WT/unifolio-$lane/frontend" ;;   # GRE lanes under $UNIFOLIO_WT_ROOT (set to /mnt/c/Users/Dell/lanes)
  b) SRC="$WT/unifolio-b-journey/frontend" ;;
  c) SRC="$WT/unifolio-c-hygiene/frontend" ;;
  a) SRC="$WT/unifolio-a-numbers/frontend" ;;
  af) SRC="$WT/unifolio-a-fixes/frontend" ;;
  ax) SRC="$WT/unifolio-a-xirr/frontend" ;;
  aw) SRC="$WT/unifolio-a-wording/frontend" ;;
  d) SRC="$WT/unifolio-d-charts/frontend" ;;
  h) SRC="$WT/unifolio-h-tutorial/frontend" ;;
  l) SRC="$WT/unifolio-l-audit/frontend" ;;
  m1) SRC="$WT/unifolio-m1/frontend" ;;   # the merged M1 candidate (a throwaway worktree)
  dp) SRC="$WT/unifolio-d-popup/frontend" ;;   # D-9 and D-10 (pop-up tests and component)
  do) SRC="$WT/unifolio-d-overview/frontend" ;;   # D-7 (Overview graph)
  di) SRC="$WT/unifolio-d-int/frontend" ;;   # integration of the Batch D part 2 lanes
  m2) SRC="$WT/unifolio-m2/frontend" ;;   # the merged M2 candidate (branch m2-candidate)
  h8) SRC="$WT/unifolio-h8/frontend" ;;   # Batch H part 2 (CAMS checklist)
  ifx) SRC="$WT/unifolio-i-fe/frontend" ;;   # Batch I front end (print route and print mode)
  ie) SRC="$WT/unifolio-i-export/frontend" ;;   # Batch I (PDF export) base
  m3) SRC="$WT/unifolio-m3/frontend" ;;   # the merged M3 candidate (branch m3-candidate)
  m4) SRC="$WT/unifolio-m4/frontend" ;;   # the merged M4 candidate (branch m4-candidate)
  xrt) SRC="$WT/unifolio-xr-rt/frontend" ;;   # XIRR leads: Codex front-end foundation and red tests (batch/xr-rt)
  xr) SRC="$WT/unifolio-xr-returns/frontend" ;;   # XIRR leads / Returns flip: integration branch batch/xr-returns
  ks) SRC="$WT/unifolio-k-search/frontend" ;;   # Batch K integration (search)
  ed) SRC="$WT/unifolio-e-dates/frontend" ;;   # Batch E (dates)
  fn) SRC="$WT/unifolio-f-nav/frontend" ;;   # Batch F (section index)
  # QA-round patches (25 Nov 2026): integration worktrees and Codex foundation lanes (see the master plan)
  vis) SRC="$WT/unifolio-vis/frontend" ;;   # visual pass: integration (batch/vis)
  vis-rt) SRC="$WT/unifolio-vis-rt/frontend" ;;   # visual pass: Codex shared constants and red tests (batch/vis-rt)
  sb) SRC="$WT/unifolio-sb/frontend" ;;   # summary bar: integration (batch/sb)
  sb-rt) SRC="$WT/unifolio-sb-rt/frontend" ;;   # summary bar: Codex foundation and red tests (batch/sb-rt)
  qa1) SRC="$WT/unifolio-qa1/frontend" ;;   # patch 1 integration (patch/qa1)
  qa2) SRC="$WT/unifolio-qa2/frontend" ;;   # patch 2 integration (patch/qa2)
  qa3) SRC="$WT/unifolio-qa3/frontend" ;;   # patch 3 integration (patch/qa3)
  qa4) SRC="$WT/unifolio-qa4/frontend" ;;   # QA-round fixes: waiting page removed, email sketches (patch/qa4)
  es7) SRC="$WT/unifolio-es7/frontend" ;;   # PDF export: honest progress (batch/es7)
  es-pr) SRC="$WT/unifolio-es-pr/frontend" ;;   # PDF export speed: print page (batch/es-pr)
  hofa) SRC="$WT/unifolio-hofa/frontend" ;;   # Head of Family part A: integration (batch/hofa)
  hofa-rt) SRC="$WT/unifolio-hofa-rt/frontend" ;;   # Head of Family part A: Codex front-end foundation (batch/hofa-rt)
  sb) SRC="$WT/unifolio-sb/frontend" ;;   # summary bar: integration (batch/sb)
  sb-rt) SRC="$WT/unifolio-sb-rt/frontend" ;;   # summary bar: Codex foundation (batch/sb-rt)
  qa1) SRC="$WT/unifolio-qa1/frontend" ;;   # patch 1 integration (patch/qa1)
  qa2) SRC="$WT/unifolio-qa2/frontend" ;;   # patch 2 integration (patch/qa2)
  qa3) SRC="$WT/unifolio-qa3/frontend" ;;   # patch 3 integration (patch/qa3)
  es7) SRC="$WT/unifolio-es7/frontend" ;;   # PDF export: honest progress (batch/es7)
  es-pr) SRC="$WT/unifolio-es-pr/frontend" ;;   # PDF export speed: print page (batch/es-pr)
  hbcd) SRC="$WT/unifolio-hbcd/frontend" ;;   # Head of Family B, C, D and D-2: integration (batch/hbcd)
  hbcd-rt) SRC="$WT/unifolio-hbcd-rt/frontend" ;;   # Head of Family B, C, D: Codex foundation (batch/hbcd-rt)
  es) SRC="$WT/unifolio-es/frontend" ;;
  # Debt program (4 Dec 2026): lane worktrees live on C:
  debt-p0-aux) SRC="/mnt/c/Users/Dell/lanes/unifolio-debt-p0-aux/frontend" ;;   # P0 Codex front-end foundation
  debt-p2-align) SRC="/mnt/c/Users/Dell/lanes/unifolio-debt-p2-align/frontend" ;;
  debt-cand) SRC="/mnt/c/Users/Dell/lanes/unifolio-debt-candidate/frontend" ;;   # merged debt candidate
  debt-p2-rt) SRC="/mnt/c/Users/Dell/lanes/unifolio-debt-p2-rt/frontend" ;;
  debt-p3-rt) SRC="/mnt/c/Users/Dell/lanes/unifolio-debt-p3-rt/frontend" ;;
  debt-p4-rt) SRC="/mnt/c/Users/Dell/lanes/unifolio-debt-p4-rt/frontend" ;;
  debt-p5-rt) SRC="/mnt/c/Users/Dell/lanes/unifolio-debt-p5-rt/frontend" ;;   # PDF export speed: integration (batch/es)
  es-pr) SRC="$WT/unifolio-es-pr/frontend" ;;   # PDF export speed: print page refactors (batch/es-pr)
  # MF new features (1 Dec 2026): red-test lanes (Codex-3) and integration lanes; WT=/mnt/c/Users/Dell/lanes
  p1a-rt) SRC="$WT/unifolio-p1-a-rt/frontend" ;;
  p1ad1-rt) SRC="$WT/unifolio-p1-ad-1-rt/frontend" ;;
  p1c1-rt) SRC="$WT/unifolio-p1-c1-rt/frontend" ;;
  p1b-rt) SRC="$WT/unifolio-p1-b-rt/frontend" ;;
  p1c3-rt) SRC="$WT/unifolio-p1-c3-rt/frontend" ;;
  p1ad2-rt) SRC="$WT/unifolio-p1-ad-2-rt/frontend" ;;
  p1c2) SRC="$WT/unifolio-p1-c2/frontend" ;;
  p1c2-rt) SRC="$WT/unifolio-p1-c2-rt/frontend" ;;
  p10b-rt) SRC="$WT/unifolio-p1-0b-rt/frontend" ;;
  # Explore (7 Dec 2026): lane worktrees live on C:
  sv2|sv2-*) SRC="/mnt/c/Users/Dell/lanes/unifolio-${lane}/frontend" ;;   # Scorer V2 lanes: sv2-copy, sv2-<card>
  ex-shell) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-x1-shell/frontend" ;;   # X1-12 shell row and routes
  ex-fe-a) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-x1-fe-a/frontend" ;;   # X1-13 part a
  ex-fe-frame) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-x1-fe-frame/frontend" ;;   # X1-14
  ex-x1) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-x1/frontend" ;;   # batch/x1 integration
  ex-fe-b) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-x1-fe-b/frontend" ;;   # X1-13 part b
  ex-rt1) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-x1-rt1/frontend" ;;   # H1-RT1 search red tests
  ex-rt2) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-x1-rt2/frontend" ;;   # H1-RT2 home red tests
  ex-rt3) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-x1-rt3/frontend" ;;   # H1-RT3 fund page red tests
  ex-homepf) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-x1-homepf/frontend" ;;
  ex-rt4) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-x1-rt4/frontend" ;;
  ex-x2) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-x2/frontend" ;;
  ex-x2-fe) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-x2-fe/frontend" ;;
  ex-x2-rt1) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-x2-rt1/frontend" ;;
  ex-x2-rt2) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-x2-rt2/frontend" ;;
  ex-x3) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-x3/frontend" ;;
  ex-x3fe) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-x3-fe/frontend" ;;
  ex-x3-rt1) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-x3-rt1/frontend" ;;
  ex-x3-rt2) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-x3-rt2/frontend" ;;
  ex-fixfe-a) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-fixfe-a/frontend" ;;
  ex-fixfe-b) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-fixfe-b/frontend" ;;
  ex-x3-rt3) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-x3-rt3/frontend" ;;
  ex-x3-sim) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-x3-sim/frontend" ;;
  ex-x4fe) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-x4-fe/frontend" ;;
  ex-x4) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-x4/frontend" ;;
  ex-x4-int) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-x4-int/frontend" ;;
  ex-x4-int2) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-x4-int2/frontend" ;;
  ex-h4-17) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-h4-17/frontend" ;;
  ex-h4-18) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-h4-18/frontend" ;;
  ex-fixfe) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-fixfe/frontend" ;;
  ex-x4-rt1) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-x4-rt1/frontend" ;;
  ex-x4-rt2) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-x4-rt2/frontend" ;;
  ex-x4-rt3) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-x4-rt3/frontend" ;;
  ex-x4-rt4) SRC="/mnt/c/Users/Dell/lanes/unifolio-explore-x4-rt4/frontend" ;;
  ag-explore-*) SRC="/mnt/c/Users/Dell/${lane}/frontend" ;;   # Antigravity folders ag-explore-<wave>-<lane> next to the lanes folder
  amc-*) SRC="$WT/unifolio-${lane}/frontend" ;;   # AMC pipelines lanes (22 Dec 2026), under $UNIFOLIO_WT_ROOT
  lt-*) SRC="$WT/unifolio-${lane}/frontend" ;;   # load times and stopped SIPs (24 Dec 2026)
  rr-*) SRC="$WT/unifolio-${lane}/frontend" ;;   # Rule Radar (26 Dec 2026)
  fe-*) SRC="$WT/unifolio-${lane}/frontend" ;;   # per-plan frontend integration worktrees (fe-b, fe-c1, fe-c3, fe-ad1, fe-ad2, fe-a)
  ag-*) SRC="$AG/${lane}/frontend" ;;
  *) echo "unknown lane $lane" >&2; exit 2 ;;
esac
[ -d "$SRC" ] || { echo "Missing $SRC" >&2; exit 2; }

DST="$HOME/cr6-fe-$lane"
BASE="$HOME/cr6-fe"
[ -d "$BASE/node_modules" ] || { echo "Missing $BASE/node_modules (the shared base)" >&2; exit 2; }
mkdir -p "$DST"
[ -d "$DST/node_modules" ] || cp -al "$BASE/node_modules" "$DST/node_modules"

rsync -a --delete --exclude node_modules --exclude dist "$SRC/" "$DST/"
# Mira's tests read the approved screens from Docs, which lies next to frontend/, so next to the mirror here.
MARKUP="$SRC/../Docs/orchestration/mira-reference/markup"
if [ -d "$MARKUP" ]; then mkdir -p "$HOME/Docs/orchestration/mira-reference/markup"; rsync -a "$MARKUP/" "$HOME/Docs/orchestration/mira-reference/markup/"; fi
cd "$DST"
export PATH="$HOME/.nvm/versions/node/v20.20.2/bin:/usr/bin:/bin"

case "$mode" in
  test)  exec npx --no-install vitest run "$@" --maxWorkers=2 ;;
  types) exec npx --no-install tsc -b ;;
  lint)  exec npx --no-install oxlint "$@" ;;
  build) exec npx --no-install vite build ;;
  *) echo "mode must be test, types, lint or build" >&2; exit 2 ;;
esac
