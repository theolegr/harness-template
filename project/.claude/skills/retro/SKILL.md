---
name: retro
description: The project's retrospective on its own harness — read what slowed the work down since the last retro (guard prompts, red checks, failed reviews, findings cut, files grown too long, the user's corrections), then change at most 3 things in this project's harness with the user's OK, each with the signal it should move, and check that the last retro's changes moved theirs. Use when the status says "retro due", or when the user says, in any language, "retro", "/retro", "rétro", "what slows us down", "improve the harness", "the harness gets in the way".
---

# retro — the harness learns from this project

The harness encodes guesses about what the agent gets wrong. This project shows
which guesses were right: a rule that keeps asking about harmless commands, a
reviewer whose findings get cut, a state file nobody can read anymore. The retro
turns that evidence into a few changes, and checks next time that they worked.

Speak the user's language. ~15 minutes, most of it theirs to decide.

## 1. Read the signals

- `./harness/scripts/retro.py` — the numbers since the last retro, and LOOK HERE:
  the ones past their threshold, each with where the cause usually is.
- `harness/RETRO.md`, the latest entry: its **Changed** lines name a signal to
  watch. Compare with today's numbers: moved the right way → kept; didn't, or
  made things worse → propose to revert it; too few items since → too early.
- `git log --oneline` since the last retro: reverts, "fix" commits right after a
  feature, the same file changed over and over.
- `harness/TEMPLATE-FEEDBACK.md`: what's not sent yet.

Read; don't fix anything yet.

## 2. Ask the user — two questions, no more

1. "Since <date>, what slowed you down or annoyed you in how I work?"
2. "What did you have to correct or repeat more than once?"

Their answers outrank the numbers. A correction made twice is a pattern
(`harness/guide/MEMORY.md` → Learning from corrections): find the principle that
was missing or vague, not a new rule.

## 3. Propose at most 3 changes

Each one, in 3 lines: **the signal** (a number or what the user said) → **the
cause** in the harness → **the change**, in which file, and **the signal to
watch** next time. Where to change, by signal:

| Signal | Usually changed in |
|---|---|
| a guard rule asking on read-only commands, or refusing a safe path | `harness/scripts/hooks/guard-bash.py` (`ASK`, `SAFE_RM`) |
| findings cut, a backlog that only grows | `.claude/agents/reviewer.md` (the bar for a finding) |
| failed review rounds | `.claude/skills/ship/SKILL.md` step 2, `harness/guide/TESTING.md` |
| red checks sent back, a slow check | `harness/scripts/harness-check.sh`, the hook's timeout |
| AGENTS.md or STATE.md too long | move detail to a guide or a skill; rewrite STATE.md |
| a correction the user repeats | a principle in `AGENTS.md` §5 or a guide |
| a step nobody uses | delete it |

Prefer removing or narrowing to adding (*build to delete*). A change that adds a
rule must say which one it replaces, or why none can go. Nothing that weakens a
safety boundary (a deny rule, the maker/checker split, an ask before a deploy or
a migration) without the user saying so in plain words.

Show the list, and **wait for an OK on each**. A refused one goes to
**Rejected** with the reason: it isn't proposed again without new evidence.

## 4. Apply and record

1. `./harness/scripts/retro.py --start` — adds today's entry to `harness/RETRO.md`
   with a snapshot of the signals (the next retro compares against it). Fill in
   its fields: plain words, the numbers that matter, no ID chains.
2. Make the accepted changes. `./harness/scripts/harness-check.sh` stays green;
   a change to the guard gets a test case in the project if it has guard tests.
3. A cause in the harness itself — every project would hit it, not just this
   one → an entry in `harness/TEMPLATE-FEEDBACK.md`, in the format at its top,
   with the fix made here. Then offer to send it upstream (an issue on the
   template repo — outward-facing: ask first), and put the link in **Sent**.
4. One commit: `chore(harness): retro <date> — <the changes in a few words>`.

## 5. Report

Three lines: what changed and what each should move, what was kept or reverted
from last time, what went to the template. The next retro is due after another
~10 items closed (`HARNESS_RETRO_EVERY`); the status says when.
