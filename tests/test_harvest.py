#!/usr/bin/env python3
"""Tests for tools/harvest.py: what the projects say about the harness, read across projects.

Run: python3 tests/test_harvest.py   (needs git and python3; exit code 1 on failure)
Two projects are written to a temp folder from the template's last commit (git archive), as an
install would leave them, then edited the way real projects are.
"""
import atexit
import importlib.util
import io
import pathlib
import shutil
import subprocess
import sys
import tarfile
import tempfile

sys.dont_write_bytecode = True
ROOT = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("harvest", ROOT / "tools/harvest.py")
harvest = importlib.util.module_from_spec(spec)
spec.loader.exec_module(harvest)
FAILS = []


def check(name, ok, got=None):
    print(("  ✓ " if ok else "  ✗ ") + name + ("" if ok else f"\n      got: {got!r}"))
    if not ok:
        FAILS.append(name)


def installed(where, name):
    """A project as init-harness.sh leaves it, from the template's HEAD."""
    d = where / name
    tar = subprocess.run(["git", "archive", "HEAD", "project"], cwd=ROOT, capture_output=True).stdout
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        t.extractall(where / "_x", filter="data") if hasattr(tarfile, "data_filter") else t.extractall(where / "_x")
    shutil.move(str(where / "_x/project"), d)
    shutil.rmtree(where / "_x")
    return d


def main():
    tmp = pathlib.Path(tempfile.mkdtemp())
    atexit.register(shutil.rmtree, tmp, True)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()

    a = installed(tmp, "alpha")
    (a / "harness/.harness-version").write_text(f"# x\ncommit: {head}\ndate: 2026-11-04\ninstalled: 2026-11-05\n")
    t = a / "harness/guide/TESTING.md"
    t.write_text(t.read_text() + "\nalpha: a rule of its own\n")
    (a / "harness/scripts/mine.py").write_text("print('mine')\n")
    (a / "harness/TEMPLATE-FEEDBACK.md").write_text("""# TEMPLATE-FEEDBACK.md

## 2026-11-12 — asks on a word

- **Area**: guard — `harness/scripts/hooks/guard-bash.py`
- **Fix here**: ask only when a deploy runs
- **Sent**: no

## 2026-11-13 — the dashboard drops a page

- **Area**: state
- **Sent**: https://github.com/o/harness-template/issues/9
""")

    b = installed(tmp, "beta")   # no .harness-version: set up before it existed
    (b / "harness/TEMPLATE-FEEDBACK.md").write_text("""# notes

## 2026-10-01 — guard-bash.py refuses rm -rf in /tmp

The guard refused 20 times. **Fix in beta**: SAFE_RM takes /tmp,
after realpath.

- **Filed**: not yet.
""")

    h = harvest.harvest([a, b])
    pa, pb = h["projects"]
    print("── versions")
    check("recorded version read", pa["version"] == head and pa["version_how"] == "recorded", pa["version_how"])
    # inferred = the last commit that changed project/ (HEAD itself may be a merge or a docs commit)
    last = subprocess.run(["git", "log", "-1", "--format=%H", "--", "project"], cwd=ROOT,
                          capture_output=True, text=True).stdout.strip()
    check("missing version inferred from the files", pb["version"] == last and pb["version_how"].startswith("inferred"),
          (pb["version"], pb["version_how"]))
    check("up to date: 0 commits behind", pa["behind"] == 0 and pb["behind"] == 0, (pa["behind"], pb["behind"]))

    print("── notes")
    guard = h["areas"].get("guard", [])
    check("both guard notes grouped, from 2 projects", {n["project"] for n in guard} == {"alpha", "beta"}, guard)
    check("the area field wins; the other is guessed",
          sorted(n["area_source"] for n in guard) == ["field", "guessed"], guard)
    check("a linked note is sent", [n["sent"] for n in h["areas"]["state"]] == [True], h["areas"].get("state"))
    check("Filed: not yet → not sent", [n["sent"] for n in guard if n["project"] == "beta"] == [False], guard)
    check("the fix made there is read, wrapped lines joined",
          any("SAFE_RM takes /tmp, after realpath" in n["fix"] for n in guard), [n["fix"] for n in guard])

    print("── edits and additions")
    check("an edited template file is listed with its lines", pa["drift"] == {"harness/guide/TESTING.md": 2},
          pa["drift"])
    check("an untouched project has no drift", pb["drift"] == {}, pb["drift"])
    check("a script added next to the harness", pa["added"] == ["harness/scripts/mine.py"], pa["added"])
    check("data files are not drift", "harness/TEMPLATE-FEEDBACK.md" not in pa["drift"])

    print("── the report")
    md = harvest.md(h)
    check("one draft per area with notes not sent", md.count("### I-?? —") == 1 and
          "### I-?? — the Bash guard" in md, md[md.find("## 5."):])
    check("the draft names both projects", "Seen in 2 projects (alpha, beta)" in md, md[md.find("## 5."):])
    check("the projects table shows the format", "| alpha |" in md and "| yes |" in md and "| old |" in md)

    print(f"\n{'✗ ' + str(len(FAILS)) + ' failed' if FAILS else '✓ harvest tests passed'}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
