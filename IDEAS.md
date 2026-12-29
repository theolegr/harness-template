# IDEAS — improvement backlog, decisions open

Ideas for the template itself, not for a project using it. Nothing here is
decided: each item states the problem, the options on the table, and what is
still open. When an item is decided, record the choice (and why) in the item,
then move it to *Decided* at the bottom — or delete it if it's dropped.

[TODO.md](TODO.md) comes first: most of these should wait for the real-world
test, which will show what the agent actually uses.

| ID | Idea | Size | Status |
|---|---|---|---|
| I-01 | Project dashboard | M | decided — A, done |
| I-02 | Safe git when several sessions share a checkout | S | decided — worktree when another session is active, done |
| I-03 | Git `pre-commit` hook running `harness-check.sh` | S | open |
| I-04 | Enforce protected paths (blind eval, `harness/template/`) | S | open |
| I-05 | Reviewer: don't trust the maker's claims | XS | open |
| I-06 | Handoff instead of compaction | S | open |
| I-07 | Simplification pass after a feature | S | open |
| I-08 | Concrete conversation rules in `SOUL.md` | XS | open |
| I-09 | Supply-chain defaults for JS projects | S | open |
| I-10 | Sandbox for unattended `loop.sh` | M | open |
| I-11 | `harness-init` only on explicit request | XS | open |
| I-12 | Slim the doctrine | M | open — after the test |
| I-13 | Support pi as an agent | S | open |
| I-14 | Guard: allow `rm -rf` in temp directories | XS | open |
| I-15 | The installer's automatic first commit | XS | decided — C, done |
| I-16 | More guard hardening | S | open |
| I-17 | Adopt skills that land in `.claude/skills/` | S | open |
| I-18 | Disk space taken by parallel worktrees | S | decided — warn and suggest, done |
| I-19 | Tell what the user must do from what they must answer | S | decided — `WAITING.md`, Q and A, done |
| I-20 | Feedback loops: the project's harness learns, the template hears it | M | decided — retro + harvest, done |

Sources: own ideas, and a comparison with [pi](https://github.com/earendil-works/pi)
(commit `69f0be6`, 2026-10-02) — see *Context* at the end. I-14 to I-17: the first real project
(an Expo app, 2026-09-29).

---

## I-01 — Project dashboard

Decided — see *Decided* at the bottom.

## I-02 — Safe git when several sessions share a checkout

Decided — see *Decided* at the bottom.

## I-03 — Git `pre-commit` hook running `harness-check.sh`

**Why.** Today the "can't finish on a red check" rule exists only for Claude
(Stop hook) and `loop.sh`. A git hook enforces it for Codex, Cursor and humans
too — what "agent-agnostic" promises. pi runs `npm run check` in pre-commit.

**Options**
- **A. Versioned hooks dir.** `harness/scripts/git-hooks/pre-commit` +
  `git config core.hooksPath` set by `init-harness.sh`. *Leaning.*
- **B. Copy into `.git/hooks/`** at init. Simple, but not versioned.
- **C. husky / pre-commit framework.** A dependency for a one-line hook.
- **D. Keep it Claude-only.**

**Open**
- A slow check on every commit: allow a fast mode (lint only) in the hook?
- Running twice with the Stop hook — skip in the hook when `.check.ok` is fresh?

## I-04 — Enforce protected paths

**Why.** `EVAL.md` says the agent that writes the code must not see the eval's
answer key; `AGENTS.md` says never read `harness/template/`. Nothing enforces
either.

**Options**
- **A. `permissions.deny` in `.claude/settings.json`** (`Read(harness/template/**)`,
  answer-key paths). No code. *Leaning for Claude.*
- **B. PreToolUse hook on Read/Edit/Write** with a list in a file — more
  flexible (messages, exceptions), more code.
- **C. Prose only**, as today.

**Open**
- Where do answer keys live by convention? (`harness/eval/private/`?)
- Other agents can't be enforced this way — only a sandbox (I-10) would.

## I-05 — Reviewer: don't trust the maker's claims

**Why.** pi's issue prompt: "do not trust analysis written in the issue;
verify independently." [reviewer.md](project/.claude/agents/reviewer.md) doesn't
say that the maker's summary is a claim to check, not a fact.

**Options**
- **A. One line in `reviewer.md`.** *Leaning.*
- **B. Don't pass the maker's summary to the reviewer at all** — only the diff
  and the acceptance criterion.

**Open** — B is stricter; does the reviewer lose useful context?

## I-06 — Handoff instead of compaction

**Why.** Compaction loses context unpredictably. pi's `handoff` extension writes
a focused prompt (decisions, files, next task) to start a fresh session.

**Options**
- **A. Last step of `/ship`:** after recording, draft the next session's prompt
  from `STATE.md` + the next item.
- **B. Standalone `/handoff` skill**, usable mid-task.
- **C. Nothing** — `STATE.md`'s session log + `BOOT.md` already do this.

**Open** — does the boot sequence already make this redundant? The real-world
test will tell.

## I-07 — Simplification pass after a feature

**Why.** Agents add wrappers, flags and defensive branches. pi's `/deslop`
simplifies a finished change, but **asks before any significant removal**
(behaviour, public API, validation, anything tested or documented).

**Options**
- **A. Skill** adapted from `/deslop`, run on demand or as a `/ship` step.
- **B. Reviewer section** that emits `FINDING:` lines → `debt` items.
- **C. Point to Claude Code's `/simplify`** in `SKILLS.md`, plus the approval
  rule in `AGENTS.md`.

**Open** — inside `/ship` (slower, every feature) or on demand?

## I-08 — Concrete conversation rules in `SOUL.md`

**Why.** pi's rules are concrete where principles are vague: "answer the
question before editing"; "on feedback, say whether you agree before saying
what you changed"; "explain as problem → example → solution".

**Options** — **A.** add 2–3 such lines to `SOUL.md`; **B.** leave as is.

## I-09 — Supply-chain defaults for JS projects

**Why.** pi pins direct deps, delays fresh releases (`min-release-age=2`),
installs with `--ignore-scripts`, and treats lockfile changes as reviewed code.

**Options**
- **A. By project type at init:** ship an `.npmrc` (`save-exact=true`,
  `min-release-age=2`) for `saas|web|api` on Node.
- **B. A rule in `AGENTS.md` / `TESTING.md`**, no files.
- **C. Nothing** — out of scope for a harness.

**Open** — Python equivalent (`uv` lock, pinned versions)?

## I-10 — Sandbox for unattended `loop.sh`

**Why.** `loop.sh` runs unattended with `acceptEdits`. The guard hook catches
known-bad commands, not everything. pi has no permissions at all and documents
containers instead (Docker, micro-VM, policy sandbox).

**Options**
- **A. `loop.sh --sandbox`** running the agent in a container.
- **B. A devcontainer** shipped with the template.
- **C. Claude Code's own sandbox settings** — check what they cover.
- **D. Document only** (a section in `LOOP.md`).

**Open** — weight vs. benefit for a solo project; Docker as a requirement?

## I-11 — `harness-init` only on explicit request

**Why.** The interview rewrites harness files; it should never start because a
message looked like a match. `disable-model-invocation: true` in the skill's
frontmatter (Claude Code and pi both support it).

**Options** — **A.** add it; **B.** keep auto-invocation.

## I-12 — Slim the doctrine

**Why.** pi's `AGENTS.md` is ~110 lines, all concrete and imperative. Ours:
~1,200 lines across `AGENTS.md`, guides, skills and agents, with some doctrine
prose. More context read every session; our own *Build to Delete* argues for
less.

**Options**
- **A. Cut by evidence:** after the real-world test, delete what the agent
  never needed.
- **B. Merge guides** (e.g. `MEMORY.md` + `SKILLS.md` into `AGENTS.md`).
- **C. Split big skills into small prompts**, pi-style (`/ship` → plan / record).
- **D. Keep** — the template is meant to be trimmed per project.

**Open** — decide only after the test.

## I-13 — Support pi as an agent

**Why.** pi already reads `AGENTS.md` and `.agents/skills/`, so most of the
template works there unchanged. Hooks and subagents don't (pi has none).

**Options**
- **A. Test and document** it as a supported agent (README, `loop.sh`
  `AGENT_CMD` example with `pi -p`).
- **B. Also port the hooks** as pi extensions (guard, stop-check).
- **C. Ignore.**

## I-14 — Guard: allow `rm -rf` in temp directories

**Why.** In the first real project, `rm -rf` on the agent's own scratch folders (`/tmp/…`,
`$TMPDIR/…`) was refused; the agent worked around it by creating new folders
instead of cleaning up.

**Options**
- **A.** Accept absolute paths under `/tmp`, `/private/tmp` and `$TMPDIR` in
  `SAFE_RM`, after `os.path.realpath` (so `/tmp/../home` doesn't slip
  through), with tests. *Leaning.*
- **B.** Keep it: zero loosening; fresh folder names work.

## I-15 — The installer's automatic first commit

Decided — see *Decided* at the bottom.

## I-16 — More guard hardening

**Why.** Still let through by the quote-aware guard (checked 2026-10-05):
`ls | xargs rm -rf`, `find … -exec rm -rf {} +`, `find … -delete`,
`git -C <dir> push --force` (a global option before the subcommand),
`env -i rm -rf …`.

**Proposal** — find the `rm` after `xargs` / `-exec`, treat `find -delete` like
`rm -rf`, skip git's global options and `env`'s options before reading the
command. One test per case in `tests/test_guard_bash.py`.

**Open** — `find -delete` on a build or cache dir: allow it, like `SAFE_RM`?

## I-17 — Adopt skills that land in `.claude/skills/`

**Why.** `npx skills add … --agent claude-code` puts a skill in
`.claude/skills/` only, where other agents don't look; in the first real project it was moved to
`.agents/skills/` by hand. `SKILLS.md` now says `--agent universal`, but a
skill installed another way still lands there.

**Option** — `link-skills.sh` adopts such a folder (a real folder in
`.claude/skills/` that isn't a harness skill): moves it to `.agents/skills/`,
links it back, prints what it did.

**Open** — may a session-start script move files on its own?

---

## Context — comparison with pi (2026-10-02)

Not the same layer: pi is a coding agent (runtime, providers, TUI, SDK); this is
a method on top of an existing agent. Comparable: pi's philosophy (minimal core,
"skips sub-agents and plan mode", extend it yourself) and the harness pi's own
repo is built with (`AGENTS.md`, `.pi/prompts`, `.pi/skills`, husky, `test.sh`).

**Where this template is ahead**
- A project layer — goal, metric, backlog, state. pi has none, by design.
- Enforced maker/checker: read-only reviewer in a fresh context, Stop hook on a
  red check. pi reviews in the same context.
- Guardrails (`guard-bash.py`). pi has no permission system.
- Onboarding interview, design skill, feedback → principle.

**Where pi is ahead**
- Battle-tested: its rules come from real incidents (sessions stomping on git,
  e2e tests burning paid tokens). Ours mostly come from reading — hence TODO.md.
- Concise, concrete instructions.
- Small single-purpose prompts (`/is`, `/pr`, `/wr`, `/cl`, `/deslop`).

The underlying difference: pi gives mechanisms, this template gives a workflow.
Both hold; our risk is doctrine piling up before it's been tested.

## Decided

<!-- ### I-XX — <idea> · <date>
Chose <option> because <reason>. Done in <commit / file>. -->

### I-20 — Feedback loops: the project's harness learns, the template hears it · 2026-12-02

**Evidence (six real projects, read on 2026-12-01).** All six keep a
`harness/TEMPLATE-FEEDBACK.md` — about 35 notes, most with the evidence, the fix
made there and its tests — in five formats, one in French. One project sent its
notes upstream (2 PRs, 3 issues); the others' say "not filed", or nothing. So
the same gap was paid for again: one project noted that the guard asks on the
*word* "deploy" (unattended runs stopped for hours); another hit it ten days
later and fixed it on its own; three
projects rewrote the secret scan; two invented the same findings triage
(occurrence × criticality, `ACCEPTED-RISKS.md`). No project could say which
template version it ran; three were behind. Inside each project, the loop that
should learn from what goes wrong (`MEMORY.md`, the monthly audit) had no
trigger and no instrument.

Chose **two loops, a human deciding in both**:
- **In each project, a retro.** The hooks log their own events — the guard's
  refusals and questions (rule + program names, never the line), the Stop
  hook's red checks — and `/ship` / `loop.sh` the review rounds, into
  `harness/.retro-events.jsonl` (git-ignored, in the main checkout so
  worktrees share it). `retro.py` adds what the backlog and the files already
  say (findings cut, sizes of the files read at boot, overdue items, notes not
  sent) and names what's past a threshold, with where its cause usually is. The
  status says when a retro is due (10 items closed, or 30 days and 3 items) and
  when the project sits idle (30 days without a commit).
  The `retro` skill: two questions to the user, at most 3 changes, each with the
  signal to watch; the next retro checks it and reverts what didn't help;
  `RETRO.md` keeps the history with a snapshot of the signals.
- **Across projects, a harvest.** `TEMPLATE-FEEDBACK.md` ships with a format
  (Area, Seen, Gap, Fix here, Template, Sent) and is the project's data; the
  status counts the notes not sent. `init-harness.sh` writes
  `harness/.harness-version`. `tools/harvest.py` (template repo only) reads the
  projects, groups the notes by area, lists the template files they edited and
  the scripts they added, and drafts an `IDEAS.md` entry per area.

Rejected: **a harness that changes itself** (every change goes through the
user: a common complaint — more to read than one can follow — is what an
unsupervised loop that only adds rules would produce); **logging the command
lines** (they may hold secrets: the rule and the program names are enough to
tell a read from an action); **a tracked event log** (a line per hook call is
noise in every diff and a conflict in every merge); **measuring how long an
"ask" waited** (it needs a PostToolUse hook on every Bash call; the count and
the programs already show the problem); **auto-filing issues upstream**
(outward-facing: the skill offers, the user OKs). Limits: the areas are guessed
from words when a note has no **Area**; events are per machine (a cloud session
starts with none); the older notes stay in their format until rewritten.
Done in `retro.py`, `state.py`, `guard-bash.py`, `stop-check.sh`, `loop.sh`,
`ship` and `retro` skills, `RETRO.md`, `TEMPLATE-FEEDBACK.md`,
`init-harness.sh`, `tools/harvest.py`; tests in `tests/test_retro.py`,
`tests/test_harvest.py`, `tests/smoke-install.sh`.

### I-19 — Tell what the user must do from what they must answer · 2026-11-04

**Evidence (three real projects, read on 2026-11-02).** Everything that waited on
the user was an "open question" in `STATE.md`, but much of it was work only they
could do. canary: 5 of its 7 "questions" were actions (an API key with a spend
limit, two tokens typed into the server's env file, secrets to move out of Notion,
an SSH passphrase), and its deploy waited on three of them. pebble: 26 questions
and 25 blocked items, the actions hidden in the blocked reasons (accountant →
registration → bank → Stripe, a lawyer's review, a domain then a mailbox to warm
up, Cloudflare tokens); 4 dates already past with nothing to show it; history
piling up inside the lines (one held 1,790 characters). The third project had
almost only decisions. None used `OPEN-DECISIONS.md`, and the user saw no
difference between a question and an open decision: both are answered in a
sentence.

Chose **two kinds in one file**, `harness/WAITING.md`: **Q** (answer in a
sentence: a choice with a recommendation, a fact, an OK) and **A** (do it
yourself, outside the session, with `Done when:` what the agent checks). One
short line each with optional `Reco:` / `Done when:` / `Blocks:` / `By:` fields;
`## Later` for what blocks nothing yet; numbers never reused (`Last numbers`).
A blocked item cites the number instead of repeating the text. `STATE.md` loses
its Open questions section (it stays short, as canary asked). The dashboard
shows Actions and Questions side by side, soonest due first, overdue in red,
*Later* folded; the status at session start lists them, overdue first; a
blocked item's chip says A or Q. Rejected: three kinds Q / OD / A (the user saw
no use for the third), a section in `STATE.md` (the file read at every boot
keeps growing). Projects set up before: `--update` adds the file, the old
Open questions and `OPEN-DECISIONS.md` are still read, as questions, and the
status asks the agent to move them. Done in `state.py`, `dashboard.py`,
`harness-status.sh`, `AGENTS.md` rule 10; tests in `tests/test_dashboard.py` and
`tests/smoke-install.sh`.

### I-18 — Disk space taken by parallel worktrees · 2026-10-10

**Evidence (a real machine, 2026-10-08).** Three worktrees open in parallel
on two real projects, the disk 90% full (45 GB free of 460). Measured: a worktree of an
npm project carries a full copy of `node_modules` (2 GB); a pnpm one shares
the store; Xcode keeps one DerivedData folder per checkout path (2.7–4.5 GB per
native build), which `git worktree remove` leaves behind. Most of the disk was
outside any project (iOS simulators 44 GB, `~/Library/Caches` 15 GB).

Chose **a check in the status, warn and suggest only**: `disk.py`, silent
while there's room, lists the other worktrees (size, merged or not) and the
Xcode builds whose folder is gone, with the command that frees each one; it
deletes nothing, the user OKs each command (`AGENTS.md` §5, rule 9). A
worktree is offered for removal only when clean, idle for an hour and merged
— a squash-merged branch shows as not merged, on purpose. Rejected: **an
agent** (nothing to change in tools, context or model: a script is enough),
**cleaning by itself** (deletes need the user's OK), **machine-wide caches**
(simulators, browsers, package managers: not one project's, and they differ
per machine — a personal cleanup, not the template).

### I-15 — The installer's automatic first commit · 2026-10-05

Chose **C, `git init` and stage only**: the interview's commit, made with the
user's OK, is the first one — the README's promise holds. Only the harness
files are staged (`AGENTS.md`, `CLAUDE.md`, `.gitignore`, `harness/`,
`.claude/`, `.agents/`), never the rest of the folder: an existing project
with an `.env` and no git would have had it committed. The same change fixes
the repo detection (`git rev-parse --is-inside-work-tree`, not `[ -d .git ]`):
in a worktree (`.git` is a file) the old check re-ran `git init` and committed
the pending work; in a package of a monorepo it created a nested repo.
Rejected: **A** (an unreviewed commit before the interview), **B** (a flag for
what should be the default). Done in `init-harness.sh`; covered by
`tests/smoke-install.sh`.

### From the first real project · 2026-10-05

Its six proposals (`PROPOSALS.md` on `feedback/first-real-project`): four are
I-14 to I-17. The other two were settled by later changes. A standard
`OPEN-DECISIONS.md` → open questions numbered `Qn` in `STATE.md`, cited by the
blocked items that wait on them (`AGENTS.md` rule 10). A home for design specs
→ the `design` skill and `harness/DESIGN.md`. Its bug fixes landed at the same time.

### I-02 — Safe git when several sessions share a checkout · 2026-10-05

**Evidence (a real project, 2026-10-02 → 05).** The user routinely ran 3 to 5 chat
sessions in the same folder. One session's `git checkout` moved the others to
its branch; commits had to be sorted file by file so as not to ship another
session's half-done work; two checks running at once overwrote each other's
build output.

Chose **C (worktrees), only when another session is active, with detection**
instead of a guard: the `SessionStart` hook `hooks/other-sessions.py` warns
when another Claude Code transcript of the project was written in the last 15
minutes from the same checkout; the session that arrives second moves to its
own worktree (`AGENTS.md` §5, rule 9; `EnterWorktree` in Claude Code). The
`Stop` hook checks the session's own checkout, not the main folder.
`harness-status.sh` lists the other worktrees. In a shared folder the rule says:
no branch switch, no `git stash`, stage explicit paths. Rejected: **A** (a guard
on `git add -A` / `stash` is a nuisance for the common single-session case),
**C always** (a worktree and a dependency install for every session, at no
gain when alone). Not counted as another session: one that ended (exit or
`/clear`, recorded by a `SessionEnd` hook in `harness/.sessions-ended`) and the
steps of one `loop.sh` run (it exports `HARNESS_LOOP`).
Limits: two sessions started the same minute may not see each
other; fixed test ports stay shared between worktrees.

### I-01 — Project dashboard · 2026-10-03

Chose **A, static HTML generated from one JSON view**: works with any agent,
no dependency, no server, and the files stay the only source. Rejected: a
claude.ai artifact (Claude-only, outside the repo), a terminal UI (more code
for little more than `harness-status.sh`).

- `harness/scripts/state.py` reads the harness files + git into one JSON;
  `harness-status.sh` (backlog) and `dashboard.py` both use it.
- `harness/scripts/dashboard.py [--open] [--watch N]` writes
  `harness/dashboard.html` (git-ignored).
- `STATE.md` stays Markdown: the `- **Health**: 🟢 …` line format is what's
  parsed; choice lists like `a | b | c` count as not filled in.
- Cut items no longer count in the backlog total (they're neither done nor left).
- Comes with `init-harness.sh --update`, so projects already set up get it
  without losing their data.
- 2026-10-08, from the first real project (11 open questions, 9 open decisions in
  its own `OPEN-DECISIONS.md`, 5 published pages): what waits on the user moved
  from a fold at the bottom of the State panel to a card under the overview,
  cross-linked with the backlog (a blocked item's `Qn` ↔ its question; an open
  decision → its questions, items and milestones). `OPEN-DECISIONS.md` is read
  when a project keeps one, still not shipped (the open questions stay the
  standard). `ARTIFACTS.md` pages are linked under the goal; URLs and Markdown
  links in the harness files are clickable. Tests: `tests/test_dashboard.py`.
  A first card, at the top of the page, was removed on 2026-10-05 (80772ce):
  it took the top and repeated the backlog and the State panel. This one sits
  under the overview and the questions left the State panel, so each shows
  once; with 11 questions and 9 decisions, the fold at the bottom hid them.
- 2026-11-04, a lighter page, more to see than to read: the backlog split by
  status in one bar (done, in progress, blocked, to do); each goal metric
  against its target as a meter (when both are numbers and more is better);
  the latest score up front with its change, the chart drawn at the width it's
  shown at (its labels were 6 px). Less twice: "Working on" hidden when it
  names the item in progress, the last session moved there from the State
  panel, a milestone's left ids folded out with their names, a shipped item's
  priority folded out, the Done list cut to the 3 newest (Up next to 8), the
  rest one click away; the same for the actions and the questions waiting on
  the user, 3 of each (soonest due, then what holds up the most), each list
  unfolded on its own. Drawn icons instead of ▶ ⛔ ✓ emoji. `state.py` read
  only the first decision of `DECISIONS.md` (its title swallowed the rest):
  fixed.
