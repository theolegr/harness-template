#!/usr/bin/env python3
"""retro.py — the signals that tell whether this project's harness helps or gets in the way.

The project's own feedback loop: the hooks and the ship skill log what went wrong along the way
(a command the guard refused or asked about, a red check the Stop hook sent back, a review that
failed), the backlog says what was shipped and what was cut; every ~10 items closed, the `retro`
skill reads these signals with the user and changes at most 3 things in the harness, each with
the signal it should move. The next retro checks it moved. History: harness/RETRO.md.

  ./harness/scripts/retro.py              # the signals since the last retro, and where to look
  ./harness/scripts/retro.py --json       # the same, as JSON
  ./harness/scripts/retro.py --due        # one line when a retro is due or the project sits idle
  ./harness/scripts/retro.py --start      # a dated entry in harness/RETRO.md, with today's signals
  ./harness/scripts/retro.py log <event> [key=value…]   # one event (hooks, ship, loop.sh)

The events go to harness/.retro-events.jsonl in the main checkout (git-ignored, shared by its
worktrees). They hold a rule and program names, never a command line: it may hold a secret.
"""
import datetime
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import state  # noqa: E402  (same folder: the same reading of the harness files)

ROOT = state.ROOT
EVENTS = "harness/.retro-events.jsonl"

# ── When a retro is due, and what counts as a signal: edit per project ──
RETRO_EVERY = int(os.environ.get("HARNESS_RETRO_EVERY", 10))   # items closed since the last retro
RETRO_DAYS = 30            # … or this many days, once a few items were closed
IDLE_DAYS = 30             # no commit for this long: re-assess before shipping anything
AGENTS_LINES = 200         # AGENTS.md says "keep it short (<200 lines)"
STATE_WORDS = 600          # STATE.md is read at every boot: state, not a diary
CUT_SHARE = 0.3            # reviewer findings later cut: above this share, the bar is too low
FAILED_ROUND_SHARE = 0.5   # failed review rounds per review
CHECK_BLOCKS = 5           # red checks the Stop hook sent back
GUARD_ASKS = 5             # questions from one guard rule…
# … asked on lines made only of these: the rule matched a word, not an action
READ_ONLY = {"cat", "head", "tail", "less", "more", "sed", "awk", "ls", "wc", "diff", "stat", "file",
             "grep", "rg", "find", "tree", "jq", "cut", "sort", "uniq", "nl", "echo", "printf", "test",
             "true", "pwd", "cd", "basename", "dirname", "realpath", "git"}


# ── The event log ──

def events_file(cwd=None):
    """harness/.retro-events.jsonl of the main checkout, so a worktree's events land with the others."""
    cwd = cwd or os.getcwd()
    try:
        r = subprocess.run(["git", "-C", cwd, "rev-parse", "--git-common-dir"],
                           capture_output=True, text=True, timeout=5)
        main = Path(cwd, r.stdout.strip()).resolve().parent if r.returncode == 0 and r.stdout.strip() else None
    except (OSError, subprocess.SubprocessError):
        main = None
    root = main if main and (main / "harness").is_dir() else ROOT
    return root / EVENTS


def log(event, cwd=None, **fields):
    """Append one event. Best effort: never raises (a hook must not fail on its bookkeeping)."""
    try:
        path = events_file(cwd)
        if not path.parent.is_dir():
            return
        row = {"ts": datetime.datetime.now().isoformat(timespec="seconds"), "event": event, **fields}
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        if path.stat().st_size > 512_000:   # keep the newest half
            lines = path.read_text(encoding="utf-8").splitlines(True)
            path.write_text("".join(lines[len(lines) // 2:]), encoding="utf-8")
    except Exception:
        pass


def events(since=None):
    out = []
    try:
        text = events_file(str(ROOT)).read_text(encoding="utf-8")
    except OSError:
        return out
    for line in text.splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if isinstance(e, dict) and (not since or str(e.get("ts", "")) > since):
            out.append(e)
    return out


# ── The last retro ──

def retros():
    """Entries of harness/RETRO.md: [(date, signals snapshot or None)], newest first."""
    out = []
    for m in re.finditer(r"^## (\d{4}-\d{2}-\d{2})\b.*?$(.*?)(?=^## |\Z)", state.read("harness/RETRO.md"),
                         flags=re.M | re.S):
        snap = re.search(r"<!-- signals (\{.*?\}) -->", m.group(2), flags=re.S)
        try:
            snap = json.loads(snap.group(1)) if snap else None
        except ValueError:
            snap = None
        out.append((m.group(1), snap))
    return sorted(out, key=lambda r: r[0], reverse=True)


# ── The signals ──

def items():
    out = []
    for f in ("harness/FEATURES.json", "harness/FEATURES-DONE.json"):
        try:
            out += [i for i in json.loads(state.read(f) or "{}").get("features", []) if isinstance(i, dict)]
        except (ValueError, AttributeError):
            pass
    return out


def last_commit():
    r = subprocess.run(["git", "log", "-1", "--format=%cs"], cwd=ROOT, capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def words(rel):
    return len(state.read(rel).split())


def signals():
    last = retros()[0] if retros() else (None, None)
    since_day = last[0]
    since_ts = (last[1] or {}).get("at") or since_day   # events are timed; items only dated
    today = datetime.date.today()

    all_items = items()
    closed = [i for i in all_items if i.get("closed") and (not since_day or str(i["closed"]) > since_day)]
    finding = [i for i in all_items if "from review of" in str(i.get("notes", ""))]
    f_closed = [i for i in finding if i in closed]
    ev = events(since_ts)
    reviews = [e for e in ev if e.get("event") == "review"]
    guard = {"ask": {}, "deny": {}, "ask_read_only": {}, "programs": {}}
    for e in (e for e in ev if e.get("event") == "guard"):
        d, rule = e.get("decision", "ask"), e.get("rule", "?")
        guard.setdefault(d, {})[rule] = guard.get(d, {}).get(rule, 0) + 1
        progs = [p for p in e.get("programs", []) if p]
        if d == "ask" and progs and set(progs) <= READ_ONLY:
            guard["ask_read_only"][rule] = guard["ask_read_only"].get(rule, 0) + 1
            for p in progs:
                guard["programs"].setdefault(rule, [])
                if p not in guard["programs"][rule]:
                    guard["programs"][rule].append(p)
    b = state.backlog()
    w = state.waiting(state.state(), b)
    lc = last_commit()
    fb = state.feedback_entries()
    return {
        "at": datetime.datetime.now().isoformat(timespec="seconds"),
        "since": since_day,
        "days_since_retro": (today - datetime.date.fromisoformat(since_day)).days if since_day else None,
        "closed": {"done": sum(i.get("status") == "done" for i in closed),
                   "cut": sum(i.get("status") == "cut" for i in closed)},
        "closed_total": len([i for i in all_items if i.get("closed")]),
        "findings": {"added": sum(1 for i in finding if not since_day or str(i.get("added", "")) > since_day),
                     "done": sum(i.get("status") == "done" for i in f_closed),
                     "cut": sum(i.get("status") == "cut" for i in f_closed)},
        "reviews": {"count": len(reviews),
                    "failed_rounds": sum(max(int(e.get("rounds", 1) or 1) - 1, 0) for e in reviews)
                    + sum(e.get("verdict") not in ("PASS", None) for e in reviews)},
        "check_blocks": sum(e.get("event") == "check-red" for e in ev),
        "guard": guard,
        "read": {"AGENTS.md lines": len(state.read("AGENTS.md").splitlines()),
                 "STATE.md words": words("harness/STATE.md"),
                 "WAITING.md words": words("harness/WAITING.md"),
                 "DECISIONS.md words": words("harness/DECISIONS.md")},
        "open_bugs_debt": sum(n for k, n in b["open_types"].items() if k in ("bug", "debt")),
        "waiting_overdue": sum(r["overdue"] for r in w["actions"] + w["questions"]),
        "idle_days": (today - datetime.date.fromisoformat(lc)).days if lc else None,
        "feedback_unsent": sum(not e["sent"] for e in fb),
    }


def look_here(s):
    """The signals past their threshold, each with where its cause usually is."""
    out = []
    for rule, n in s["guard"]["ask"].items():
        ro = s["guard"]["ask_read_only"].get(rule, 0)
        if n >= GUARD_ASKS and ro * 2 >= n:
            progs = ", ".join(s["guard"]["programs"].get(rule, [])[:6])
            out.append(f"the guard's \"{rule}\" rule asked {n} times, {ro} on read-only commands ({progs}): "
                       f"it matches a word, not an action — narrow it (harness/scripts/hooks/guard-bash.py, ASK)")
        elif n >= GUARD_ASKS:
            out.append(f"the guard's \"{rule}\" rule asked {n} times: each one waits for you — is it the right "
                       f"line between asking and letting through?")
    for rule, n in s["guard"]["deny"].items():
        if n >= GUARD_ASKS:
            out.append(f"the guard refused \"{rule}\" {n} times: what was the agent trying to do? "
                       f"(a safe path for SAFE_RM, or a rule in AGENTS.md)")
    f = s["findings"]
    if f["done"] + f["cut"] >= 5 and f["cut"] / (f["done"] + f["cut"]) > CUT_SHARE:
        out.append(f"{f['cut']} of {f['done'] + f['cut']} reviewer findings closed were cut: the bar for a finding "
                   f"is too low (.claude/agents/reviewer.md)")
    r = s["reviews"]
    if r["count"] >= 3 and r["failed_rounds"] / r["count"] > FAILED_ROUND_SHARE:
        out.append(f"{r['failed_rounds']} failed review rounds for {r['count']} reviews: plans miss what the "
                   f"reviewer checks (ship step 2, harness/guide/TESTING.md)")
    if s["check_blocks"] >= CHECK_BLOCKS:
        out.append(f"the Stop hook sent {s['check_blocks']} red checks back: is the check run before stopping, "
                   f"or is it flaky or too slow?")
    rd = s["read"]
    if rd["AGENTS.md lines"] > AGENTS_LINES:
        out.append(f"AGENTS.md is {rd['AGENTS.md lines']} lines (its own limit: {AGENTS_LINES}): move detail "
                   f"to a guide or a skill")
    if rd["STATE.md words"] > STATE_WORDS:
        out.append(f"STATE.md is {rd['STATE.md words']} words, read at every boot: rewrite it, history "
                   f"lives in git and FEATURES-DONE.json")
    if s["waiting_overdue"]:
        out.append(f"{s['waiting_overdue']} overdue in WAITING.md: still true, or settle / drop them")
    if s["feedback_unsent"]:
        out.append(f"{s['feedback_unsent']} notes for the template not sent (harness/TEMPLATE-FEEDBACK.md)")
    return out


def delta(now, before, key):
    if not before or not isinstance(before.get(key), (int, float)):
        return ""
    d = now[key] - before[key]
    return f" ({'+' if d >= 0 else ''}{d})" if d else ""


# ── When ──

def nudges():
    """At most two lines for the status: a retro is due; the project sat idle."""
    out = []
    rs = retros()
    since = rs[0][0] if rs else None
    n = sum(1 for i in items() if i.get("closed") and (not since or str(i["closed"]) > since))
    days = (datetime.date.today() - datetime.date.fromisoformat(since)).days if since else 0
    if n >= RETRO_EVERY or (since and days >= RETRO_DAYS and n >= 3):
        last = f"since the last one ({since})" if since else "and no retro yet"
        out.append(f"↻ retro due — {n} items closed {last}: say \"retro\" (/retro), ~15 min")
    lc = last_commit()
    if lc:
        idle = (datetime.date.today() - datetime.date.fromisoformat(lc)).days
        if idle >= IDLE_DAYS:
            out.append(f"⚠ idle {idle} days (last commit {lc}) — re-read GOAL.md with the strategist "
                       f"before shipping anything")
    return out


# ── Output ──

def report(s):
    before = (retros()[0][1] if retros() else None) or {}
    since = f"since the last retro ({s['since']}, {s['days_since_retro']} days)" if s["since"] else "since the start"
    c, f, r, g = s["closed"], s["findings"], s["reviews"], s["guard"]
    lines = [f"RETRO SIGNALS — {since}",
             f"  closed: {c['done']} done, {c['cut']} cut · reviewer findings: {f['added']} added, "
             f"{f['done']} done, {f['cut']} cut",
             f"  reviews logged: {r['count']}, failed rounds: {r['failed_rounds']} · red checks sent back: "
             f"{s['check_blocks']}"]
    asks = ", ".join(f"{k} {n}" for k, n in sorted(g["ask"].items(), key=lambda x: -x[1])) or "none"
    denies = ", ".join(f"{k} {n}" for k, n in sorted(g["deny"].items(), key=lambda x: -x[1])) or "none"
    lines.append(f"  guard asked: {asks} · refused: {denies}")
    rd, rb = s["read"], before.get("read") or {}
    lines.append("  size: " + " · ".join(f"{k.split()[0]} {v} {k.split()[1]}{delta(rd, rb, k)}"
                                          for k, v in rd.items()))
    lines.append(f"  open bugs + debt: {s['open_bugs_debt']}{delta(s, before, 'open_bugs_debt')} · overdue for "
                 f"you: {s['waiting_overdue']} · notes for the template not sent: {s['feedback_unsent']}")
    if not (g["ask"] or g["deny"] or r["count"] or s["check_blocks"]) and not events():
        lines.append("  (no event logged yet: the hooks log them from now on)")
    tips = look_here(s)
    lines.append("")
    lines.append("LOOK HERE" if tips else "Nothing past its threshold.")
    lines += [f"  ⚠ {t}" for t in tips]
    return "\n".join(lines)


ENTRY = """## {date} — retro

<!-- signals {snapshot} -->

- **Signals**: <the 3–5 that stood out, in plain words, with their numbers>
- **Last time**: <each change of the previous retro: kept (its signal moved), reverted, or too early to tell>
- **Changed**: <1. what, in which file — the signal behind it — watch: the signal that should move>
- **Rejected**: <a proposal the user turned down, and why — or none>
- **To the template**: <a TEMPLATE-FEEDBACK.md entry, or none>

"""


def start():
    p = ROOT / "harness/RETRO.md"
    today = datetime.date.today().isoformat()
    text = p.read_text(encoding="utf-8") if p.exists() else "# RETRO.md\n\n"
    if re.search(rf"^## {today}\b", text, flags=re.M):
        print(f"  · harness/RETRO.md already has an entry for {today}: fill that one in")
        return
    s = signals()
    entry = ENTRY.format(date=today, snapshot=json.dumps(s, ensure_ascii=False, separators=(",", ":")))
    m = re.search(r"^## ", text, flags=re.M)   # newest first, under the header
    text = text[:m.start()] + entry + text[m.start():] if m else text.rstrip("\n") + "\n\n" + entry
    p.write_text(text, encoding="utf-8")
    print(f"  + harness/RETRO.md: entry {today}, with today's signals — fill in its fields")


def main(argv):
    if argv[:1] == ["log"] and len(argv) > 1:
        fields = dict(a.split("=", 1) for a in argv[2:] if "=" in a)
        log(argv[1], **fields)
    elif argv[:1] == ["--due"]:
        for line in nudges():
            print(line)
    elif argv[:1] == ["--start"]:
        start()
    elif argv[:1] == ["--json"]:
        s = signals()
        json.dump({**s, "look_here": look_here(s)}, sys.stdout, indent=2, ensure_ascii=False)
        print()
    elif not argv:
        print(report(signals()))
    else:
        print(__doc__.split("\n\n")[2], file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
