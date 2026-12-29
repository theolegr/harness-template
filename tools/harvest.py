#!/usr/bin/env python3
"""harvest.py — what the projects that run this harness say about it.

The template's side of the feedback loop. Each project notes the gaps it finds in the harness in
harness/TEMPLATE-FEEDBACK.md, adapts the harness's files to its needs, and adds scripts of its own
next to them. This reads all of it, across projects, and prints one report:

  1. the projects: the template version each runs (harness/.harness-version, or inferred from its
     files for a project set up before the file existed), how far behind it is, its notes, its retros;
  2. the notes, grouped by area of the harness, the areas seen by the most projects first;
  3. the template files the projects edited (their local fixes and adaptations), the most edited first;
  4. what the projects added next to the harness (scripts, hooks, agents);
  5. draft entries for IDEAS.md, one per area with notes not sent yet — to edit, not to paste blindly.

It reads; it writes nothing but --out. The areas are guessed from words when a note has no
**Area** field: check them.

  python3 tools/harvest.py                    # every project under ~/Projects that has a harness/
  python3 tools/harvest.py ~/Projects/app-a ~/Projects/app-b
  python3 tools/harvest.py --root ~/code --out harvest.md
  python3 tools/harvest.py --json
"""
import argparse
import difflib
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
TEMPLATE = Path(__file__).resolve().parent.parent

# the template's own parser of TEMPLATE-FEEDBACK.md: one reading, tested once
_spec = importlib.util.spec_from_file_location("harness_state", TEMPLATE / "project/harness/scripts/state.py")
state = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(state)

# the project's data: its own content, not an edit of the template's
DATA = {"harness/GOAL.md", "harness/STATE.md", "harness/WAITING.md", "harness/FEATURES.json", "harness/EVAL.md",
        "harness/PLAN.md", "harness/DECISIONS.md", "harness/DESIGN.md", "harness/ARTIFACTS.md", "harness/RETRO.md",
        "harness/TEMPLATE-FEEDBACK.md", "AGENTS.md"}   # AGENTS.md: filled in by the interview, compared apart

# area → (label, words that point to it). The first area with the most hits wins.
AREAS = {
    "guard": ("the Bash guard — hooks/guard-bash.py", ["guard-bash", "guard", "rm -rf", "deploy", "heredoc", "mcp"]),
    "secrets": ("the secret scan — harness-check.sh", ["secret", "token"]),
    "check": ("the check and the Stop hook — harness-check.sh, stop-check.sh",
              ["harness-check", "stop-check", "stop hook", "timeout", "npm test", "jest"]),
    "state": ("status and dashboard — state.py, dashboard.py, harness-status.sh",
              ["state.py", "dashboard", "harness-status", "bullet"]),
    "install": ("install and update — init-harness.sh", ["init-harness", "--update", "harness-new", "merge", "chmod",
                                                         "adopt", "existing project"]),
    "backlog": ("the backlog — FEATURES.json, feature.sh", ["feature.sh", "features.json", "backlog", "item type",
                                                            "same id", "ids"]),
    "review": ("the reviewer and the ship loop — reviewer.md, ship, loop.sh", ["reviewer", "finding", "/ship",
                                                                               "ship skill", "accepted-risks", "loop.sh"]),
    "sessions": ("parallel sessions — other-sessions.py, worktrees", ["worktree", "parallel", "other-sessions",
                                                                       "sessions-ended"]),
    "waiting": ("what waits on the user — WAITING.md, clocks", ["waiting", "open question", "clock", "expire",
                                                                 "abandon", "idle", "kill gate"]),
    "design": ("the design skill — DESIGN.md", ["design"]),
    "docs": ("how much the harness makes the agent write — STATE.md, DECISIONS.md, AGENTS.md",
             ["too much", "words", "append", "to read", "grows"]),
}


def git(*args, cwd=TEMPLATE):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else ""


# ── The template's history ──

def template_commits():
    """[(sha, date)] of the commits that changed project/, newest first."""
    return [tuple(l.split("\t")) for l in git("log", "--format=%H\t%cs", "--", "project").splitlines() if "\t" in l]


def tree(sha):
    """{path under project/: blob sha} at a commit."""
    out = {}
    for line in git("ls-tree", "-r", sha, "--", "project").splitlines():
        meta, path = line.split("\t", 1)
        out[path[len("project/"):]] = meta.split()[2]
    return out


def blob(path):
    r = subprocess.run(["git", "hash-object", str(path)], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def file_at(sha, rel):
    return git("show", f"{sha}:project/{rel}")


# ── One project ──

def version(p, commits, trees):
    """(sha, date, how): from harness/.harness-version, else the template commit whose files match the
    project's copy of the template (harness/template/project/) or, without it, the project's own files."""
    v = {}
    for line in (p / "harness/.harness-version").read_text().splitlines() if (p / "harness/.harness-version").exists() else []:
        k, sep, val = line.partition(":")
        if sep and not line.startswith("#"):
            v[k.strip()] = val.strip()
    if v.get("commit", "unknown") != "unknown":
        return v["commit"], v.get("date"), "recorded"
    base = p / "harness/template/project"
    src = base if base.is_dir() else p
    hashes = {}
    best = (-1, None, None)
    for sha, date in commits:   # newest first: on a tie, the newest commit with the same files
        files = trees[sha]
        score = 0
        for rel, b in files.items():
            if rel in DATA:
                continue
            if rel not in hashes:
                hashes[rel] = blob(src / rel) if (src / rel).is_file() else None
            score += hashes[rel] == b
        if score > best[0]:
            best = (score, sha, date)
    how = "inferred from harness/template/" if base.is_dir() else "inferred from its files"
    return best[1], best[2], how


def changed_lines(a, b):
    return sum(1 for l in difflib.unified_diff(a.splitlines(), b.splitlines(), lineterm="", n=0)
               if l[:1] in "+-" and not l.startswith(("+++", "---")))


def drift(p, sha):
    """{template file: lines the project changed} against the version it runs."""
    base = p / "harness/template/project"
    out = {}
    for rel in tree(sha) if sha else {}:
        if rel in DATA or not (p / rel).is_file():
            continue
        try:
            mine = (p / rel).read_text(encoding="utf-8")
            theirs = (base / rel).read_text(encoding="utf-8") if (base / rel).is_file() else file_at(sha, rel)
        except (OSError, UnicodeDecodeError):
            continue
        n = changed_lines(theirs, mine)
        if n:
            out[rel] = n
    return out


def additions(p, head_files):
    """Scripts, hooks and agents the project added next to the harness's own."""
    out = []
    for d in ("harness/scripts", ".claude/agents"):
        for f in sorted((p / d).rglob("*")) if (p / d).is_dir() else []:
            rel = str(f.relative_to(p))
            if f.is_file() and "__pycache__" not in rel and not rel.endswith((".harness-new", ".pyc")) \
                    and rel not in head_files:
                out.append(rel)
    return out


def area_of(entry):
    a = entry["fields"].get("area", "").split()[0].strip("—-,|`").lower() if entry["fields"].get("area") else ""
    if a in AREAS or a == "other":
        return a, "field"
    title, body = entry["title"].lower(), entry["body"].lower()
    hits = {k: sum(5 * title.count(w) + body.count(w) for w in words) for k, (_, words) in AREAS.items()}
    k = max(hits, key=hits.get)
    return (k if hits[k] else "other"), "guessed"


def fix_line(entry):
    """What the project already did about it: its **Fix here** field, or the line that says so."""
    f = entry["fields"]
    for k in ("fix here", "fixed here", "changed here", "done here"):
        if f.get(k):
            return f[k]
    for k, v in f.items():  # "Fix in <project>"
        if k.startswith("fix in") and v:
            return v
    # the paragraph that starts with it, up to a blank line or the next bullet
    m = re.search(r"\*\*(?:Fix|Fixed|Changed|Done) (?:in|here)[^*]*\*\*.*?(?=\n\s*\n|\n\s*[-*] |\Z)",
                  entry["body"], flags=re.S)
    return " ".join(re.sub(r"\*\*", "", m.group(0)).split()) if m else ""


def project(p, commits, trees, head):
    sha, date, how = version(p, commits, trees)
    order = [c for c, _ in commits]
    behind = order.index(sha) if sha in order else None
    text = (p / "harness/TEMPLATE-FEEDBACK.md").read_text(encoding="utf-8") \
        if (p / "harness/TEMPLATE-FEEDBACK.md").exists() else ""
    notes = []
    for e in state.feedback_entries(text):
        area, src = area_of(e)
        notes.append({"date": e["date"], "title": e["title"], "sent": e["sent"], "area": area,
                      "area_source": src, "fix": fix_line(e)[:300]})
    retro_text = (p / "harness/RETRO.md").read_text(encoding="utf-8") if (p / "harness/RETRO.md").exists() else ""
    return {"name": p.name, "path": str(p), "version": sha, "version_date": date, "version_how": how,
            "behind": behind, "notes": notes, "drift": drift(p, sha), "added": additions(p, head),
            "retros": re.findall(r"^## (\d{4}-\d{2}-\d{2})", retro_text, flags=re.M),
            "formatted": "**Sent**" in text}


def find_projects(root):
    return sorted(d for d in Path(root).expanduser().iterdir()
                  if d.is_dir() and (d / "harness").is_dir() and (d / "AGENTS.md").exists()
                  and d.resolve() != TEMPLATE)


# ── The report ──

def harvest(paths):
    commits = template_commits()
    trees = {sha: tree(sha) for sha, _ in commits}
    head = {f"{k}" for k in tree("HEAD")}
    projects = [project(Path(p).resolve(), commits, trees, head) for p in paths]
    areas = {}
    for pr in projects:
        for n in pr["notes"]:
            areas.setdefault(n["area"], []).append({**n, "project": pr["name"]})
    files = {}
    for pr in projects:
        for rel, n in pr["drift"].items():
            files.setdefault(rel, []).append((pr["name"], n))
    return {"template_head": commits[0] if commits else None, "projects": projects, "areas": areas, "files": files}


def md(h):
    out = ["# Harvest — what the projects say about the harness", ""]
    head = h["template_head"]
    if head:
        out += [f"Template: `{head[0][:7]}` ({head[1]}). Read-only report: decide in IDEAS.md, then mark the notes "
                f"**Sent** in each project.", ""]

    out += ["## 1. Projects", "", "| Project | Runs | Behind | Notes (not sent) | Retros | Format |",
            "|---|---|---|---|---|---|"]
    for p in h["projects"]:
        ver = f"`{p['version'][:7]}` {p['version_date'] or ''}" if p["version"] else "?"
        if p["version_how"] != "recorded":
            ver += f" ({p['version_how']})"
        behind = "—" if p["behind"] is None else ("up to date" if p["behind"] == 0 else f"{p['behind']} commits")
        unsent = sum(not n["sent"] for n in p["notes"])
        out.append(f"| {p['name']} | {ver} | {behind} | {len(p['notes'])} ({unsent}) | "
                   f"{p['retros'][0] if p['retros'] else 'none'} | {'yes' if p['formatted'] else 'old'} |")

    out += ["", "## 2. Notes, by area (most projects first)", ""]
    ranked = sorted(h["areas"].items(), key=lambda kv: (-len({n["project"] for n in kv[1]}),
                                                        -sum(not n["sent"] for n in kv[1])))
    for area, notes in ranked:
        label = AREAS.get(area, ("other",))[0]
        projs = sorted({n["project"] for n in notes})
        out += [f"### {label} — {len(projs)} project{'s' if len(projs) > 1 else ''} ({', '.join(projs)})", ""]
        for n in sorted(notes, key=lambda n: (n["sent"], n["date"] or "")):
            mark = "sent" if n["sent"] else "**not sent**"
            guess = " · area guessed" if n["area_source"] == "guessed" else ""
            out.append(f"- {n['project']} {n['date'] or ''} — {n['title']} ({mark}{guess})")
            if n["fix"]:
                out.append(f"  - fixed there: {n['fix']}")
        out.append("")

    out += ["## 3. Template files the projects edited", "",
            "Lines changed against the version each project runs: local fixes worth taking back, or adaptations.", ""]
    for rel, who in sorted(h["files"].items(), key=lambda kv: (-len(kv[1]), -sum(n for _, n in kv[1]))):
        out.append(f"- `{rel}` — " + ", ".join(f"{p} ({n})" for p, n in sorted(who, key=lambda x: -x[1])))

    out += ["", "## 4. Added next to the harness", ""]
    for p in h["projects"]:
        if p["added"]:
            out.append(f"- {p['name']}: " + ", ".join(f"`{a}`" for a in p["added"]))

    out += ["", "## 5. Drafts for IDEAS.md", "",
            "One per area with notes not sent yet, most projects first. Edit before adding.", ""]
    for area, notes in ranked:
        todo = [n for n in notes if not n["sent"]]
        if not todo:
            continue
        label = AREAS.get(area, ("other",))[0]
        projs = sorted({n["project"] for n in todo})
        out += [f"### I-?? — {label}", "",
                f"**Why.** Seen in {len(projs)} project{'s' if len(projs) > 1 else ''} ({', '.join(projs)}):"]
        out += [f"- {n['project']} ({n['date'] or 'undated'}): {n['title']}" for n in todo]
        fixes = [n for n in todo if n["fix"]]
        if fixes:
            out += ["", "**Already fixed in a project** — the first option to weigh:"]
            out += [f"- {n['project']}: {n['fix']}" for n in fixes]
        out += ["", "**Open** — which fix to take; then mark these notes **Sent** in their projects.", ""]
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("projects", nargs="*", help="project folders (default: every project under --root)")
    ap.add_argument("--root", default="~/Projects", help="where to look for projects (default ~/Projects)")
    ap.add_argument("--json", action="store_true", help="JSON instead of Markdown")
    ap.add_argument("--out", help="write the report to this file")
    a = ap.parse_args()
    paths = a.projects or (find_projects(a.root) if Path(a.root).expanduser().is_dir() else [])
    if not paths:
        print(f"no project with a harness/ under {a.root} — name them: harvest.py <dir>…", file=sys.stderr)
        return 1
    h = harvest(paths)
    text = json.dumps(h, indent=2, ensure_ascii=False) + "\n" if a.json else md(h)
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
        print(f"  + {a.out}")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
