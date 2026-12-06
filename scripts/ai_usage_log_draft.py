"""Draft one member's AI Usage Log rows from Claude Code transcripts and git commits.

Pulls two kinds of real evidence, so nobody has to retype them:
  1. Every prompt typed into Claude Code for this repo on THIS machine
     (transcripts are stored per user, so they are only yours).
  2. Every git commit by YOU (your git user.name by default) whose message
     carries "Co-Authored-By: Claude".

Rows go to docs/ai_usage_log/drafts/<member>.csv, one file per member, so
members' logs never mix. The human columns (verification, decision) stay
"[มนุษย์กรอก]": only the member can say what they checked and decided.

Usage (from the repository root):
  python scripts/ai_usage_log_draft.py --member p1 --since 2026-12-04
  python scripts/ai_usage_log_draft.py --member p3 --since 2026-12-04 --grep "CS443|SQL|ETL"
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

HUMAN = "[มนุษย์กรอก]"
BANGKOK = timezone(timedelta(hours=7))  # transcripts store UTC; the course deadline is Asia/Bangkok
FIELDS = [
    "log_id", "date", "member", "step", "tool", "prompt", "ai_output",
    "ai_self_check", "verification", "decision", "evidence", "decision_ref",
]


def local_date(ts: str) -> str:
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(BANGKOK).date().isoformat()
    except ValueError:
        return ts[:10]


def default_sessions_dir(repo: Path) -> Path:
    # Claude Code stores transcripts under ~/.claude/projects/<cwd with separators as "-">.
    slug = re.sub(r"[:\\/]", "-", str(repo.resolve()))
    return Path.home() / ".claude" / "projects" / slug


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=repo, capture_output=True, text=True, encoding="utf-8", check=True
    ).stdout.strip()


def prompts_from_transcripts(sessions_dir: Path, since: str, pattern: str | None):
    rows = []
    for path in sorted(sessions_dir.glob("*.jsonl")):
        for line in path.open(encoding="utf-8"):
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if rec.get("type") != "user" or rec.get("isSidechain"):
                continue
            if (rec.get("origin") or {}).get("kind") != "human":
                continue
            content = (rec.get("message") or {}).get("content")
            if isinstance(content, list):  # text blocks only, skip tool results
                content = "\n".join(
                    b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text"
                )
            if not isinstance(content, str) or not content.strip():
                continue
            date = local_date(rec.get("timestamp") or "")
            if date < since or (pattern and not re.search(pattern, content, re.I)):
                continue
            rows.append({
                "date": date,
                "tool": f"Claude Code {rec.get('version', '')}".strip(),
                "prompt": " ".join(content.split())[:500],
                "evidence": f"transcript {path.stem} {rec.get('timestamp', '')}",
            })
    return rows


def claude_commits(repo: Path, since: str, author: str):
    out = git(repo, "log", "--all", f"--since={since}", f"--author={author}", "-i",
              "--grep=Co-Authored-By: Claude", "--format=%h%x1f%ad%x1f%s", "--date=short")
    rows = []
    for line in out.splitlines():
        sha, date, subject = line.split("\x1f")
        rows.append({
            "date": date,
            "tool": "Claude Code (commit)",
            "prompt": "[ดู transcript ของวันเดียวกัน]",
            "ai_output": subject,
            "evidence": f"commit {sha}",
        })
    return rows


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--member", required=True, help="your member code: p1, p2, p3, p4 or p5")
    p.add_argument("--since", required=True, help="YYYY-MM-DD, earliest date to include")
    p.add_argument("--grep", help="only prompts matching this regex (e.g. CS443)")
    p.add_argument("--author", help="git author to match (default: your git user.name)")
    p.add_argument("--sessions-dir", type=Path, help="override the transcript folder")
    p.add_argument("--out", type=Path, help="default: docs/ai_usage_log/drafts/<member>.csv")
    args = p.parse_args()

    repo = Path.cwd()
    author = args.author or git(repo, "config", "user.name")
    sessions = args.sessions_dir or default_sessions_dir(repo)
    rows = prompts_from_transcripts(sessions, args.since, args.grep) if sessions.exists() else []
    rows += claude_commits(repo, args.since, author)
    rows.sort(key=lambda r: r["date"])

    out = args.out or repo / "docs" / "ai_usage_log" / "drafts" / f"{args.member}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({
                "log_id": "", "member": args.member, "step": HUMAN, "ai_output": "[สรุปสั้นๆ]",
                "ai_self_check": "", "verification": HUMAN, "decision": HUMAN, "decision_ref": "",
                **r,
            })
    print(f"{len(rows)} draft rows -> {out} (author: {author}; transcripts: "
          f"{sessions if sessions.exists() else 'not found'})")


if __name__ == "__main__":
    main()
