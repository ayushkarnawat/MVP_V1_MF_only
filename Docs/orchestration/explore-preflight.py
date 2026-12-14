"""Pre-flight check for an Explore handoff, run by Claude before giving a prompt out.

Usage:  python explore-preflight.py <worktree> <plan.md> <TaskId> [<TaskId> ...]

For each task heading `### Task <id>:` in the plan, reads its **Files:** line and checks that every
backticked path after `Modify` exists in the worktree and every path after `Create` does not.
Also prints every `from app...` module and `app.` dotted name found in the Interfaces line, flagged
MISSING when the module file is absent, so a wrong name is caught before Codex stops on it.
Standard library only. A clean run prints OK per task.
"""
import re
import sys
from pathlib import Path


def main(root: str, plan: str, ids: list[str]) -> int:
    text = Path(plan).read_text(encoding="utf8")
    bad = 0
    for tid in ids:
        m = re.search(rf"^### Task {re.escape(tid)}\b.*?(?=^### Task |^## |\Z)", text, re.S | re.M)
        if not m:
            print(f"{tid}: task not found in plan")
            bad += 1
            continue
        block = m.group(0)
        files = re.search(r"\*\*Files:\*\*(.*?)(?:\n\*\*Interfaces|\n- \[ \])", block, re.S)
        problems = []
        if files:
            line = files.group(1)
            mode = None
            for part in re.split(r"(Create|Modify|Test)\b", line):
                if part in ("Create", "Modify", "Test"):
                    mode = part
                    continue
                for p in re.findall(r"`([A-Za-z0-9_./<>-]+\.[a-z]{1,4})`", part):
                    if "<" in p or "/" not in p:
                        continue
                    exists = (Path(root) / p).exists()
                    if mode == "Modify" and not exists:
                        problems.append(f"Modify path missing: {p}")
                    if mode == "Create" and exists:
                        problems.append(f"Create path already exists: {p}")
        for dotted in sorted(set(re.findall(r"\b(app\.[a-z_]+(?:\.[a-z_]+)+)", block))):
            if not (Path(root) / "backend" / (dotted.replace(".", "/") + ".py")).exists() and not (
                    Path(root) / "backend" / dotted.replace(".", "/") / "__init__.py").exists():
                problems.append(f"module not found: {dotted}")
        print(f"{tid}: " + ("OK" if not problems else "; ".join(problems)))
        bad += bool(problems)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2], sys.argv[3:]))
