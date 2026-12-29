#!/usr/bin/env python3
"""Tests for the project's feedback loop: retro.py, the guard's events, and how state.py reads
harness/TEMPLATE-FEEDBACK.md and harness/.harness-version.

Run: python3 tests/test_retro.py   (needs git and python3; exit code 1 on failure)
Each check runs the scripts in a small project written to a temp folder.
"""
import atexit
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "project/harness/scripts"
sys.path.insert(0, str(SCRIPTS))
import state  # noqa: E402

ENV = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1",
       "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
       "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com", "PYTHONDONTWRITEBYTECODE": "1"}
FAILS = []


def check(name, ok, got=None):
    print(("  ✓ " if ok else "  ✗ ") + name + ("" if ok else f"\n      got: {got!r}"))
    if not ok:
        FAILS.append(name)


def sh(*args, cwd, env=None, stdin=None):
    return subprocess.run(args, cwd=cwd, env={**ENV, **(env or {})}, input=stdin,
                          capture_output=True, text=True)


def item(i, status, closed=None, notes="", kind="feature"):
    d = {"id": f"F-{i:03d}", "type": kind, "name": f"item {i}", "status": status, "priority": "p1",
         "acceptance": "it works", "notes": notes, "added": "2026-01-01"}
    if closed:
        d["closed"] = closed
    return d


def project():
    """A project with the harness scripts, 12 closed items (5 reviewer findings, 3 of them cut),
    one commit."""
    d = pathlib.Path(tempfile.mkdtemp())
    atexit.register(shutil.rmtree, d, True)
    shutil.copytree(SCRIPTS, d / "harness/scripts", ignore=shutil.ignore_patterns("__pycache__"))
    done = [item(i, "done", "2026-01-10") for i in range(1, 8)]
    done += [item(8, "done", "2026-01-10", "from review of F-001", "bug"),
             item(9, "done", "2026-01-10", "from review of F-002", "debt")]
    done += [item(i, "cut", "2026-01-10", f"from review of F-00{i}", "debt") for i in (10, 11, 12)]
    (d / "harness/FEATURES-DONE.json").write_text(json.dumps({"features": done}))
    (d / "harness/FEATURES.json").write_text(json.dumps({"features": [item(20, "todo")]}))
    (d / "AGENTS.md").write_text("# AGENTS\n" + "line\n" * 250)
    (d / "harness/STATE.md").write_text("# STATE\n" + "word " * 700)
    (d / ".gitignore").write_text("harness/.retro-events.jsonl\n")
    sh("git", "init", "-q", cwd=d)
    sh("git", "add", "-A", cwd=d)
    sh("git", "commit", "-qm", "init", cwd=d)
    return d


def retro(d, *args, env=None):
    return sh(sys.executable, "harness/scripts/retro.py", *args, cwd=d, env=env)


def guard(d, cmd, cwd):
    payload = json.dumps({"tool_input": {"command": cmd}, "cwd": str(cwd)})
    return sh(sys.executable, str(d / "harness/scripts/hooks/guard-bash.py"), cwd=cwd, stdin=payload)


def main():
    print("── retro.py: the signals")
    d = project()
    s = json.loads(retro(d, "--json").stdout)
    check("closed items counted", s["closed"] == {"done": 9, "cut": 3}, s["closed"])
    check("reviewer findings: 5 added, 2 done, 3 cut", s["findings"] == {"added": 5, "done": 2, "cut": 3}, s["findings"])
    check("findings cut above the share → look here", any("reviewer findings closed were cut" in t
                                                            for t in s["look_here"]), s["look_here"])
    check("AGENTS.md over 200 lines → look here", any("AGENTS.md is 251 lines" in t for t in s["look_here"]),
          s["look_here"])
    check("STATE.md too long → look here", any("STATE.md is 702 words" in t for t in s["look_here"]), s["look_here"])

    print("── the guard's events, from a worktree, land in the main checkout")
    wt = d.parent / (d.name + "-wt")
    atexit.register(shutil.rmtree, wt, True)
    sh("git", "worktree", "add", "-q", str(wt), "-b", "wt", cwd=d)
    for cmd in ("ls deploy/", "sed -n 1,9p scripts/deploy.sh", "cat deploy/x.env", "head deploy/a",
                "wc -l deploy/b", "./deploy.sh", "rm -rf src"):
        r = guard(d, cmd, wt)
    check("the guard still answers (deny on rm -rf)", '"deny"' in r.stdout, r.stdout)
    ev = [json.loads(l) for l in (d / "harness/.retro-events.jsonl").read_text().splitlines()]
    check("7 events in the main checkout", len(ev) == 7, len(ev))
    check("none in the worktree", not (wt / "harness/.retro-events.jsonl").exists())
    check("an event holds the rule and the programs, not the command",
          ev[0] == {**ev[0], "event": "guard", "decision": "ask", "rule": "deploy", "programs": ["ls"]}
          and "deploy/" not in json.dumps(ev[0]), ev[0])
    retro(d, "log", "check-red")
    retro(d, "log", "review", "id=F-001", "rounds=3", "verdict=PASS")
    retro(d, "log", "review", "id=F-002", "rounds=2", "verdict=FAIL")
    s = json.loads(retro(d, "--json").stdout)
    check("guard: 6 asks on deploy, 5 of them on read-only lines",
          s["guard"]["ask"] == {"deploy": 6} and s["guard"]["ask_read_only"] == {"deploy": 5}, s["guard"])
    check("a rule asking on read-only lines → look here, with the programs",
          any('"deploy" rule asked 6 times, 5 on read-only' in t and "ls, sed, cat" in t for t in s["look_here"]),
          s["look_here"])
    check("reviews: 2, failed rounds 2 + 2", s["reviews"] == {"count": 2, "failed_rounds": 4}, s["reviews"])
    check("red checks: 1", s["check_blocks"] == 1, s["check_blocks"])
    text = retro(d).stdout
    check("the text report shows the signals", "RETRO SIGNALS — since the start" in text and "LOOK HERE" in text, text)

    print("── when a retro is due")
    out = retro(d, "--due").stdout
    check("12 items closed, no retro yet → due", "retro due — 12 items closed and no retro yet" in out, out)
    out = retro(d, "--due", env={"HARNESS_RETRO_EVERY": "20"}).stdout
    check("under HARNESS_RETRO_EVERY → not due", "retro due" not in out, out)
    r = retro(d, "--start")
    body = (d / "harness/RETRO.md").read_text()
    check("--start adds a dated entry with a snapshot", "— retro" in body and "<!-- signals {" in body, body[:300])
    check("after the retro → not due", "retro due" not in retro(d, "--due").stdout)
    retro(d, "--start")
    check("--start twice the same day adds one entry", (d / "harness/RETRO.md").read_text().count("— retro") == 1)
    s = json.loads(retro(d, "--json").stdout)
    check("events before the retro no longer count", s["guard"]["ask"] == {} and s["check_blocks"] == 0, s["guard"])
    check("the report compares with the snapshot", s["since"] is not None)

    print("── an idle project")
    sh("git", "commit", "-q", "--allow-empty", "-m", "old", cwd=d,
       env={"GIT_COMMITTER_DATE": "2020-01-01T00:00:00", "GIT_AUTHOR_DATE": "2020-01-01T00:00:00"})
    out = retro(d, "--due").stdout
    check("no commit for 30+ days → idle, re-read the goal", "⚠ idle" in out and "last commit 2020-01-01" in out, out)

    print("── state.py: the notes for the template")
    fb = state.feedback_entries("""# TEMPLATE-FEEDBACK.md
<!--
## YYYY-MM-DD — the format's example: not an entry
- **Sent**: no
-->
## 2026-11-12 — guard asks on a word

- **Area**: guard — `harness/scripts/hooks/guard-bash.py`
- **Seen**: 12 prompts
- **Sent**: no

## 2026-11-13 — sent one

- **Area**: check
- **Sent**: https://github.com/o/harness-template/issues/9

## 2026-10-27 — older format

- **Filed**: not yet.

## 2026-11-04 — fixed upstream already

Fixed upstream in the template of 2026-11-04.

### TB-01 — an id heading

Some text.

## Envoyé

| Date | Quoi | Lien |
|---|---|---|
| 2026-10-05 | a sent row | [PR #1](https://github.com/o/r/pull/1) |

## À envoyer

| Relevé le | Quoi |
|---|---|
| 2026-10-06 | a row to send, mentioned in PR #2 |
""")
    titles = [e["title"] for e in fb]
    check("5 entries + 2 rows, the format's example skipped", len(fb) == 7 and "the format's example: not an entry"
          not in " ".join(titles), titles)
    sent = {e["title"]: e["sent"] for e in fb}
    check("Sent: no → not sent", sent["guard asks on a word"] is False, sent)
    check("Sent: a link → sent", sent["sent one"] is True, sent)
    check("Filed: not yet → not sent", sent["older format"] is False, sent)
    check("fixed upstream → sent", sent["fixed upstream already"] is True, sent)
    check("an id heading is an entry", sent.get("TB-01 — an id heading") is False, sent)
    check("a row under a Sent heading → sent", sent["a sent row"] is True, sent)
    check("a row under a to-send heading → not sent, whatever it cites", sent["a row to send, mentioned in PR #2"]
          is False, sent)
    check("fields are read", fb[0]["fields"].get("area", "").startswith("guard"), fb[0]["fields"])

    print("── the template's own TEMPLATE-FEEDBACK.md has no entry")
    own = state.feedback_entries((ROOT / "project/harness/TEMPLATE-FEEDBACK.md").read_text())
    check("the shipped file counts 0 entries", own == [], own)

    print(f"\n{'✗ ' + str(len(FAILS)) + ' failed' if FAILS else '✓ retro tests passed'}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
