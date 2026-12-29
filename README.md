# Project Harness — bootstrap template

A portable, agent-agnostic harness that gives any new project (SaaS, app, website,
API, bot) a strong base: identity, a measurable goal, a boot sequence, a feature
tracker, verification instruments, memory architecture, a self-improvement loop,
and an outer loop with orchestration patterns.

Works with Claude Code, Codex, Cursor — anything that reads `AGENTS.md`. The
hooks, skills and subagents are Claude Code's; other agents get the same rules
as prose in `AGENTS.md`, plus the checks inside `loop.sh`.

It comes out of my own setup: the harness I use to run my projects with
agents, distilled from what I read and tested. It's opinionated — take it,
then adapt it to your project (and delete what doesn't earn its place).

**New here? Read [GUIDE.md](GUIDE.md)** — the whole workflow on a concrete
example, driven from a chat with Claude Code.

> **Status: early.** The scripts (install, backlog, checks, hooks, `loop.sh`)
> are tested on throwaway projects. The chat workflow — `/ship`, the reviewer
> and strategist subagents, the hooks — has run on three real projects (about
> 70 items shipped). Not yet run for real: the `design` skill as written and
> `loop.sh` with a real Claude. Details in [TODO.md](TODO.md). Issues and
> feedback welcome.

## How it works

1. **Install** — `init-harness.sh my-project` copies the harness into a new or
   existing project, then Claude interviews you (~10 min) and fills in the
   goal, the stack and its commands, the first features and the autonomy rules.
2. **Work** — every session starts from the real state (a hook shows goal,
   current item, git state). In the chat, `/ship` takes one backlog item at a
   time: plan → your OK → build → a read-only `reviewer` subagent checks it →
   the item is recorded and committed. A `strategist` subagent helps decide what
   comes next. Unattended, `loop.sh` runs the same loop.
3. **Guard rails** — Claude Code hooks refuse destructive commands, ask before
   migrations and deploys, and send the agent back to work when it tries to stop
   on a red check.
4. **Update** — `init-harness.sh --update my-project` brings in a new version
   of the template: files you never edited are replaced, edits on both sides are
   merged (3-way), and your project data is never touched.
5. **Learn** — the hooks log what slows the work down; every ~10 items a
   `/retro` changes at most 3 things in the project's harness, with your OK, and
   checks next time they helped. Gaps in the harness itself go to
   `harness/TEMPLATE-FEEDBACK.md`, which `tools/harvest.py` reads across your
   projects to improve the template (see *The feedback loops*).

## Why

> Agent = Model + Harness. Same model, better harness: LangChain took their
> coding agent from 52.8% to 66.5% on Terminal Bench 2.0 by changing only the
> harness ([source](https://www.langchain.com/blog/improving-deep-agents-with-harness-engineering)).
> **The harness is the product.**

Projects fail with agents not because the model is weak but because there's no
environment: no stated goal, no state, no boot sequence, no verification, no
"one thing at a time" discipline. This template is that environment.

## Bootstrap

```bash
git clone https://github.com/theolegr/harness-template ~/harness-template
~/harness-template/init-harness.sh my-project
```

`my-project` can be a new folder or an existing repo. The template is copied
into `my-project/harness/template/` (git-ignored, without the template's own `.git`).

The init copies the files (below), then **starts Claude, which interviews you**
(~10 min: project, stack + commands, goal + metric, first features, autonomy)
and fills everything in. It shows the result and commits only with your OK.
(In a folder that isn't a git repo yet, the install runs `git init` and stages
the harness files — nothing else in the folder, nothing committed.)

- Options: `--name "My Project"`, `--type saas|web|app|api|bot|cli` (free text, e.g. `"mobile app"`), `--no-interview`.
- Or copy the template into the project first and run it from there:
  `mkdir -p my-project/harness && cp -R /path/to/harness-template my-project/harness/template`,
  then `cd my-project && ./harness/template/init-harness.sh`.
- Re-run the interview any time (new goal, new features): `/harness-init` in Claude Code.
- A fresh project has no tests yet: `harness-check.sh` passes with a warning
  ("proves nothing about the code yet"). Once the first feature exists, the
  test command set by the interview makes it a real gate.
- Non-destructive — existing files are never touched; if the harness version
  differs, it is written next to yours as `<file>.harness-new` for review
  (not for your data: `GOAL.md`, `STATE.md`, `FEATURES.json`… are just kept).

### Update a project already set up

New version of the template, project already filled in — bring it up to date
without losing anything:

```bash
git -C ~/harness-template pull
~/harness-template/init-harness.sh --update my-project
```

`harness/template/` (the copy installed last time) tells your edits from the
template's. A file you never edited is replaced; a file the template didn't
change stays yours; when both changed it, the two are merged (3-way) if the
edits don't overlap, else yours is kept and the new version written next to it
as `<file>.harness-new`. A file you deleted is not re-added; new files are
added. Your data (`GOAL.md`, `STATE.md`, `WAITING.md`, `FEATURES.json`, `EVAL.md`, `PLAN.md`,
`DECISIONS.md`, `DESIGN.md`, `ARTIFACTS.md`, `RETRO.md`, `TEMPLATE-FEEDBACK.md`) is never touched — no merge, no `.harness-new`; the
update only says when the template's version of one changed (the new one is in
`harness/template/project/`). No interview, no commit — review with `git diff`, then commit.
`harness-status.sh` lists the `.harness-new` files until you've merged and
deleted them.

`harness/template/` is replaced on each update: don't keep notes there (a file
you added is kept, with a warning). A bug or a gap in the harness itself goes in
`harness/TEMPLATE-FEEDBACK.md` in your project — tracked by git, one entry per
gap in the format at its top — then upstream as an issue or a PR, its link in
**Sent**. `harness/.harness-version` (tracked) records the template commit the
project runs; each `--update` rewrites it when the version changes.

## What you get

```
my-project/
├── AGENTS.md              ← entry point, read by every agent
├── CLAUDE.md              ← "@AGENTS.md" (Claude Code imports AGENTS.md)
├── harness/               ← committed: this project's harness
│   ├── GOAL.md  STATE.md  WAITING.md  FEATURES.json  PLAN.md  EVAL.md  DECISIONS.md
│   ├── guide/             ← how we work (changes rarely)
│   ├── scripts/           ← status, dashboard, check, loop
│   └── template/          ← git-ignored copy of this template
├── .claude/
│   ├── settings.json          ← hooks: boot state, Bash guard, stop-on-red-check
│   ├── agents/reviewer.md     ← read-only reviewer (the checker) → findings to the backlog
│   ├── agents/strategist.md   ← read-only strategist: overview, brainstorm, new items
│   ├── skills/ship/           ← the outer loop, in the chat ("ship the next one")
│   ├── skills/design/         ← visual direction before the first screen (UI projects)
│   ├── skills/retro/          ← what slows the work down → at most 3 changes to the harness
│   └── skills/harness-init/   ← the interview
└── .agents/skills/        ← project skills, any agent (linked into .claude/skills/ for Claude Code)
```

In this repo, everything that gets copied lives in [`project/`](project/).

### Project state — `harness/` (changes every session)

| File | Role |
|---|---|
| `AGENTS.md` (root) | Entry point / onboarding for agents |
| `GOAL.md` | Target + metric + constraints + the `/goal` contract |
| `STATE.md` | Current state of the world |
| `WAITING.md` | What waits on you, and only on you: **questions** (`Q1`…) you answer in a sentence — a choice with the agent's recommendation, a fact, an OK — and **actions** (`A1`…) you must do yourself outside the session — an account, a key, a payment, a call, a draft to review — each with how the agent will check it's done. Optional `By:` date (overdue shows red), `Blocks:` items; `## Later` for what blocks nothing yet. A blocked backlog item cites the number. Numbers are never reused |
| `FEATURES.json` | Backlog (JSON, not MD): features `F-`, bugs `B-`, tech debt `D-` — only the work left |
| `FEATURES-DONE.json` | Archive of done/cut features (created by `feature.sh`) |
| `EVAL.md` | Instruments + blind scoring + score history |
| `PLAN.md` | Active plan (separate from execution) |
| `DECISIONS.md` | Decision log (ADR-lite), in-repo |
| `DESIGN.md` | Visual direction and the values to build UI with (brief, tokens, components, layout per size); `no UI` for a CLI or an API |
| `RETRO.md` | The project's retros: the signals that stood out, at most 3 changes to the harness each with the signal it should move, what last time's changes did, what the user turned down. Newest first |
| `TEMPLATE-FEEDBACK.md` | Gaps found in the harness itself, one entry each (Area, Seen, Gap, Fix here, Template, Sent); the status counts the ones not sent upstream |
| `.harness-version` | The template commit the project runs, written by `init-harness.sh` (don't edit) |
| `ARTIFACTS.md` | Links to the pages published outside the repo (design canvases, diagrams, shared mockups), current or archived; the dashboard links them under the goal |

### How we work — `harness/guide/` (changes rarely)

| File | Role |
|---|---|
| `BOOT.md` | 7-step session init + end-of-session routine |
| `SOUL.md` | Identity, voice, pushback rules, **autonomy boundaries** |
| `TESTING.md` | Test conventions + contracts + adversarial verification |
| `LOOP.md` | The outer loop, the 5 parts of any automation, monthly audit, parallel work (worktrees, fresh context, cost) |
| `MEMORY.md` | Where knowledge lives + learning from corrections (feedback → **principle**, not rule) |
| `SKILLS.md` | External skills the agent may suggest (augment, never replace the harness) + excluded tools |

### Executable — `harness/scripts/`

| File | Role |
|---|---|
| `harness-status.sh` | **Show** state, don't describe it — including what waits on you (`WAITING.md`), overdue first, and the harness itself: the template version, notes for the template not sent, a retro due, a project idle |
| `dashboard.py` | The same state as one HTML page (`harness/dashboard.html`, git-ignored): progress (the backlog split by status in one bar), what's in progress and the last session, milestones, what waits on you (`WAITING.md`: the actions only you can do, then the questions, soonest due first, the 3 most pressing of each shown and the rest one click away, overdue in red, each linked to the items and milestones it holds up; *Later* folded), the backlog as one ordered list (details fold out; a blocked item links to the action or question it waits on; only the 3 newest shipped shown, the rest one click away), each metric against its target as a meter, the latest score and its trend, state, decisions, commits; the published pages (`ARTIFACTS.md`) one click away under the goal. Rewritten at the end of each Claude turn once it exists; an open tab reloads itself. `--open`, `--watch`. A view — writes nothing else |
| `state.py` | The state as JSON — what `harness-status.sh` and `dashboard.py` read; agents can too |
| `harness-check.sh` | The verification instrument (exit code); `TEST_CMD` / `LINT_CMD` at the top |
| `disk.py` | When the disk runs low (under 15% free, 50 GB at most), shows what this project could free: the other worktrees (size, merged or not; `git worktree remove` for the clean, idle, merged ones) and the Xcode builds whose folder is gone. Suggests the commands, never runs them. In the status at session start, silent while there's room |
| `loop.sh` | Outer loop engine with enforced maker/checker split |
| `retro.py` | The project's feedback loop: the signals since the last retro (guard questions and refusals, on read-only lines or not; red checks; failed review rounds; reviewer findings cut; size of the files read at every boot; overdue items; notes for the template not sent), each past its threshold with where its cause usually is. `--due`: the status line when a retro is due (`HARNESS_RETRO_EVERY`, 10 items) or the project idle (30 days); `--start`: a dated `RETRO.md` entry with a snapshot; `log`: what the hooks call |
| `link-skills.sh` | Links each `.agents/skills/<name>` into `.claude/skills/` (the only place Claude Code loads skills from); run at session start |
| `feature.sh` | `add` a feature / bug / debt item; change a status — `done` / `cut` archives it to `FEATURES-DONE.json`; `blocked "<reason>"` keeps the reason apart; notes are appended, never replaced |
| `hooks/other-sessions.py` | SessionStart hook: warns when another agent session is active in the same folder (→ work in a worktree); SessionEnd (`end`): records the session as ended |
| `hooks/stop-check.sh` | Stop hook: the agent can't end a turn on a red `harness-check` (checks the session's own worktree) |
| `hooks/guard-bash.py` | PreToolUse hook: refuses force-push / `rm -rf` / `reset --hard`, asks before migrations & deploys |

## The 5 principles, mechanically enforced

1. **Context beats instructions** — `harness-status.sh` shows real state.
2. **Planning ≠ execution** — `loop.sh` phases `[1/5]` → `[2/5]`, hard gate.
3. **Feedback loops non-negotiable** — `harness-check.sh` exit code + `EVAL.md`; the Stop hook
   won't let the agent finish on a red check.
4. **One thing at a time** — `FEATURES.json` + `loop.sh` pick exactly one item.
5. **The codebase IS the documentation** — decisions live in the repo.

## Agents and skills (Claude Code)

| | Role | Writes code? |
|---|---|---|
| `ship` skill | The outer loop in the chat: pick one item → plan (you OK it) → build → reviewer → record | yes (the main agent) |
| `retro` skill | Every ~10 items: the signals + two questions to the user → at most 3 changes to the project's harness, each OK'd, each with the signal it should move | harness files only |
| `reviewer` agent | PASS/FAIL against the acceptance criterion; non-blocking `FINDING:` lines become `bug` / `debt` items | no — read-only |
| `strategist` agent | Overview, questions, brainstorm; proposes new items tied to the goal, flags items to cut | no — read-only |
| `harness-init` skill | The interview (init, or re-run to change goal / stack / features) | harness files only |
| `design` skill | UI projects, before the first screen: a design interview (audience, feel, references — inspiration or copy? —, platforms and sizes, copy language), 2–3 mockup directions, iterations, then `DESIGN.md` | mockups and harness files only |

Why only two agents: an agent earns its place when it changes the **tools**
(read-only), the **context** (fresh, no author bias) or the **model**. A
"planner" or "UI expert" persona is just a prompt — that knowledge goes in a
skill or in `AGENTS.md`. That's why design is a skill: it has to ask the user
questions and show mockups in the chat, which a subagent can't; the design
check at build time is a section of the `reviewer`. Both agents are pinned to the strongest model
(`model: opus`): see *Model routing* in `harness/GOAL.md`.

## The two loops

- **Inner loop** (agent): read → code → test → fix. Fast, automated.
- **Outer loop**: discover → plan → execute → verify → record → measure. In a
  chat, the `ship` skill runs it with you at the plan gate; unattended, `loop.sh` does.
  Verification is `harness-check.sh` **plus a separate reviewer agent**
  (`VERIFIER_CMD`, maker ≠ checker; the `reviewer` agent has no write tools, and the
  loop fails the review if the working tree changed) — self-evaluation doesn't work; models grade
  their own work ~10–25% higher. A failed item is marked `blocked` and the loop
  stops; it never retries on top of broken code.

Plus a third: the **self-improvement loop** that observes what goes wrong and
patches the process itself — see *The feedback loops*.

## The feedback loops

The harness encodes guesses about what an agent gets wrong. Each project shows
which guesses hold. Two loops turn that evidence into changes, both with a
human deciding.

**In each project — the retro.** The hooks log, without the agent's help, what
went wrong along the way: each command the guard refused or asked about (its
rule and the programs of the line, never the line: it may hold a secret), each
red check the Stop hook sent back; `/ship` and `loop.sh` log each review's
rounds. The backlog already says what was shipped and what was cut. The status
says `↻ retro due` every ~10 items closed; the `retro` skill reads
`retro.py`'s signals, asks the user what slowed them down and what they had to
repeat, and proposes at most 3 changes — narrowing or deleting before adding —
each with the signal it should move. The next retro checks it moved, else
reverts. `harness/RETRO.md` keeps the history. Example: a guard that asks on
the word "deploy" also asks on `ls deploy/` or `sed -n … deploy.sh`, and an
unattended run waits on it for hours; `retro.py` reports such a rule as
*asking on read-only commands*, with the programs.

**Across projects — the harvest.** A cause in the harness itself goes to the
project's `harness/TEMPLATE-FEEDBACK.md`, with the fix made there. In the
template repo, `python3 tools/harvest.py` (every project under `~/Projects`, or
the folders you name) reads them all and prints one report: the template
version each project runs and how far behind it is (inferred from its files
when it predates `.harness-version`), the notes grouped by area — the areas
seen in the most projects first, sent or not —, the template files each project
edited, the scripts they added, and a draft `IDEAS.md` entry per area with
notes not sent yet. You decide in `IDEAS.md`; the projects get the fix with
`--update`.

## Hooks — the rules the agent can't skip (Claude Code)

A hook is a script Claude Code runs by itself at a given moment. The agent
doesn't choose to run it, so it can't forget or bypass it. These are wired in
`.claude/settings.json`:

| When | Script | Effect |
|---|---|---|
| Session start | `link-skills.sh`, `harness-status.sh` | Project skills are linked for Claude Code; goal, current feature and git state are injected into the agent's context (the BOOT happens by itself); when the disk runs low, what could be freed (`disk.py`) |
| Session start | `hooks/other-sessions.py` | Another session wrote from this folder in the last 15 min and hasn't ended → a warning: the late one works in its own worktree (`AGENTS.md` §5) |
| Session end | `hooks/other-sessions.py end` | Records the session as ended (`harness/.sessions-ended`, git-ignored), so the next one doesn't take it for parallel work |
| Before each Bash command | `hooks/guard-bash.py` | **Refuses** force-push, `reset --hard`, `clean -f`, `branch -D`, `rm -rf` (except build/cache dirs); **asks** before migrations, `DROP`/`TRUNCATE`, deploys; each refusal or question is logged for the retro (rule and programs, never the command) |
| When the agent wants to stop | `hooks/stop-check.sh` | Runs `harness-check.sh` in the session's checkout if files changed; if red, the agent gets the error and must keep working (blocks once in a row at most); each block is logged for the retro |
| When the agent wants to stop | `dashboard.py` | Rewrites `harness/dashboard.html` if you've generated it once (never blocks) |

- **The guard is a safety net, not a sandbox.** It matches command patterns, so
  it catches an agent's mistakes, not every way to do damage: a script, or
  `find … -delete`, can still remove files (known gaps: [IDEAS.md](IDEAS.md)
  I-16). For unattended runs, use a sandbox (I-10).
- **Adapt the guard**: edit `SAFE_RM` and `ASK` at the top of `guard-bash.py`.
  In a non-interactive run (`claude -p`, `loop.sh`), "ask" means refused — on purpose.
- **Turn off**: the Stop check with `HARNESS_STOP_CHECK=0`; any hook with `/hooks`
  in Claude Code, or by removing its entry from `.claude/settings.json`.
- **Let the agent run your commands**: add them to `permissions.allow` in
  `.claude/settings.json` (the interview adds install/test/lint/dev).
- Other agents (Codex, Cursor…) don't run these hooks: for them the rules stay
  prose in `AGENTS.md`, plus the checks inside `loop.sh`.

## Build to delete

Every file here encodes an assumption about what the model *can't* do. As models
improve, those assumptions expire. **Test by turning components off.** If quality
doesn't change, delete the component. A harness that only ever grows becomes
overhead. See `EVAL.md` → "future-proofing test".

## Tests (this repo)

```bash
python3 tests/test_guard_bash.py   # the Bash guard: what it refuses, asks, lets through
python3 tests/test_dashboard.py    # state.py + dashboard.py: what waits on you, published pages, links
python3 tests/test_retro.py        # retro.py, the guard's events, TEMPLATE-FEEDBACK.md and the version
python3 tests/test_harvest.py      # tools/harvest.py on two throwaway projects
bash tests/smoke-install.sh        # install on a throwaway project, run its scripts, --update it
```

No dependencies beyond `git`, `bash` and `python3`. CI runs them all on Linux and macOS.

## Credits

Distilled from about 25 articles and threads on agent harnesses. The ideas
that shaped it, and where they come from:

- **Sai Rahul** — harness engineering: the 5 artifacts, the 5 principles, build to delete
- **Akshay Pachaar** — the anatomy of an agent harness (12 components)
- **Addy Osmani** — loop engineering: the loop primitives
- **Elvis Sun** — goals as loss functions, blinded evals
- **Thariq** — dynamic workflows in Claude Code, why the default harness breaks
- **0xcodez**, **argona0x** — graph engineering: nodes, edges, Amdahl's law
- **Warp** / **Buzz** — agent feedback loops: principles over rules, skills as code
- **Tony Simons** — SOUL.md: identity and autonomy boundaries
- Pieces on memory engineering, self-improving skills, revenue loops (the
  5-part automation, the loop audit), `/goal` + `/loop` — and, as
  counterpoints, on minimalism ("world-class agentic engineer", "stop building
  Foxconn factories").

## License

[MIT](LICENSE).
