"""Cut one or more tasks out of the load times / stopped SIPs plans into a packet for a worker.

python Docs/orchestration/lt-packets/cut.py B1 B3 --lane "C:\\Users\\Dell\\lanes\\unifolio-lt-c1" --branch batch/lt-c1 [--note note.md] [--out c1-run2] [--copy]
"""
import argparse, re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PLANS = ROOT / "Docs/superpowers/plans"
PREFIX = {"lt": "2026-12-23-load-times-sips", "rr": "2026-12-26-rule-radar"}


def section(lines: list[str], start: str) -> str:
    """From the heading that starts with `start` to the next heading of the same or a higher level. Code blocks are skipped."""
    out, level, fenced = [], 0, False
    for line in lines:
        fence = line.lstrip().startswith("```")
        heading = None if fenced or fence else re.match(r"(#+) ", line)
        if level and heading and len(heading[1]) <= level:
            break
        if not level and heading and line.startswith(start):
            level = len(heading[1])
        if level:
            out.append(line)
        if fence:
            fenced = not fenced
    if not out:
        sys.exit(f"heading not found: {start}")
    return re.sub(r"\n---\s*$", "", "\n".join(out).rstrip()).rstrip() + "\n"


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("ids", nargs="+")
    p.add_argument("--lane", required=True)
    p.add_argument("--branch", required=True)
    p.add_argument("--plan", choices=PREFIX, default="lt")
    p.add_argument("--note")
    p.add_argument("--out")
    p.add_argument("--copy", action="store_true")
    a = p.parse_args()
    front = a.ids[0].startswith("F")
    lines = (PLANS / f"{PREFIX[a.plan]}-{'frontend-packets' if front else 'backend'}-plan.md").read_text(encoding="utf8").splitlines()
    tasks = [section(lines, f"## Packet {i}:" if front else f"### Task {i}:") for i in a.ids]
    worker = "Antigravity (front end only)" if front else "Codex (back end only)"
    parts = [f"# Packet {' + '.join(a.ids)}\n\n**Worker:** {worker}. **Folder:** `{a.lane}`. **Branch:** `{a.branch}`.\n"
             "Everything you need is in this file. Commits, reviews and steps marked (Claude) are not yours.\n"]
    if a.note:
        parts.append("## Notes for this run (they win over the task text)\n\n" + Path(a.note).read_text(encoding="utf8").strip() + "\n")
    parts += [section(lines, "## Global Constraints"), *tasks]
    pictures = []
    for name in dict.fromkeys(n.strip() for t in tasks for m in re.findall(r"^\*\*Attach:\*\* (.+)$", t, re.M) for n in m.split(",")):
        f = ROOT / name
        if not f.is_file():
            sys.exit(f"attached file missing: {name}")
        if f.suffix == ".png":
            pictures.append(name)
        else:
            parts.append(f"## Attached: {name}\n\n````{ {'.py': 'python', '.tsx': 'tsx', '.css': 'css'}.get(f.suffix, '') }\n{f.read_text(encoding='utf8').rstrip()}\n````\n")
    if pictures:
        parts.append("## Pictures (open them, they are in this folder)\n\n" + "".join(f"- `{n}`\n" for n in pictures))
    out = Path(f"Docs/orchestration/{a.plan}-packets") / f"{a.out or '-'.join(a.ids)}.md"
    (ROOT / out).parent.mkdir(exist_ok=True)
    (ROOT / out).write_text("\n".join(parts), encoding="utf8", newline="\n")
    if a.copy:
        for n in [out, *pictures]:
            target = Path(a.lane) / n
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / n, target)
    print(f"{out} {(ROOT / out).stat().st_size} bytes, {len(pictures)} pictures{', copied' if a.copy else ''}")


main()
