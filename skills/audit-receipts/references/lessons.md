# Lessons

Findings get fixed one at a time, and the same kinds of mistake come back unless something changes how the code is written. A lesson turns a recurring pattern in the verified findings into one proposed guard: a check, a shared way of doing it, or a rule. Lessons are proposed, never applied.

Lessons are written in Standard and Deep mode, after the ledger check passes, so they rest only on verified findings.

## Sweep for more of each pattern

A reviewer who finds a mistake usually finds it once, in its own slice, though the same mistake often sits in other slices too. So before grouping, take each verified finding at `low` or above, whatever its category, and ask what code causes it: a docs or test finding usually has a line of code behind it too. Where that cause is code you can search for, such as a call, an idiom or a misused API (a secret compared with `==` rather than a constant-time compare, a temporary file written and never removed), search the whole repo for the same thing, starting from the code its `CITE` lines quote.

Don't do the sweep yourself: by now your context holds the whole audit, and a lead sweeping at the end of it settles for the first search. Hand it to fresh agents that raised none of the findings. Give each one about 40 verified findings at `low` or above, keeping each slice's or flow's findings together, and start them all at once, so a large audit's sweep takes minutes rather than one agent working through every finding. Number them 1, 2 and on, and give each this brief, filled in:

```text
You're sweeping a codebase audit of <repo path> at commit <commit> for more of each verified finding's cause.
The audit folder is audits/<name>: its notes/ hold the findings (FIND, CITE) and verify/ their verdicts.
Your findings: <their IDs>.
Read the section "Sweep for more of each pattern" of <skill-dir>/references/lessons.md and do what it says for each of your findings.
Write the SWEPT lines and the new findings' FIND, CITE, FIX and LIKE lines, with IDs P<n>-1, P<n>-2 and on, to audits/<name>/notes/SWEEP-<n>.txt, the only file you may write.
Don't verify the new findings or write lessons. Return only how many lines you wrote.
```

For each verified finding at `low` or above, or each group of them with one cause, the sweep writes what it searched and what it found: `SWEPT <ids>: <the search, such as a grep pattern and where> -> <the matches it led to, or "no more">`. Where the cause can't be searched for, say so and why after the `->`. In Standard and Deep the check reports a finding with no `SWEPT` line as `NOT SWEPT`, so no finding's cause goes unsearched.

Each sweep agent reads each match in place and writes the ones that are the same mistake to its `notes/SWEEP-<n>.txt`, as `FIND`, `CITE` and `FIX` lines with IDs `P<n>-1`, `P<n>-2` and on, each with a `LIKE <its id> <id of the finding it repeats>` line. Then verify them as any finding is, into `verify/SWEEP.txt`, and run the check again. A match that's safe in its context isn't a finding.

## Find the patterns

Group the verified findings (Confirmed, Likely or Overstated) by the mistake behind them, not by file or category. "Three tests that mock the function they test" is a pattern; "three test findings" isn't. One pattern means one cause and one fix: if the findings would need different fixes, they're different patterns, however a theme such as "docs drift" or "rules not enforced" groups them. Typical ones: exports nothing uses, tests that can't fail, docs drifting from the code, a check one handler makes and its siblings skip, the same rule written in several places.

A lesson needs at least two verified findings at `low` or above of one pattern, or one finding at the bar. Nits never count, judged by the final severity after any Overstated verdict. Every group the sweep's `LIKE` lines join with two or more such findings, or one at the bar, gets a lesson, or a `NOLESSON <id>: <why>` line in `lead.txt`, such as a pattern already fixed upstream; the check reports a group with neither as `NO LESSON`. Nits, Refuted and Unverified findings never count, and the check reports a lesson that rests on fewer as `WEAK LESSON`.

## Look for an existing rule

Before proposing anything, search the project's instruction files, contributing guide, lint config, ADRs and review guide for a rule that already covers the pattern. If one exists and was broken, the lesson proposes enforcing it (a lint rule, a test, a CI step), never restating it. Record it as `existing rule <path:line>`, or `existing rule none`.

## Choose the guard

Take the strongest guard that's cheap to add, in this order:

1. **check:** an automated check that fails on the mistake: a lint rule, a type, a test, a CI step. Name the tool and the rule, such as "knip in CI, failing on unused exports".
2. **pattern:** one shared way of doing it, such as a helper every handler calls, recorded in an ADR so new code follows it. Name where the helper would live and which findings it replaces.
3. **rule:** a line in the project's instruction files, only when neither fits. It's short, says what to do rather than what to avoid, and names the findings it comes from.

Instruction files have a budget: every line costs every agent that reads them. A new rule replaces an older one where it can, and the draft shows the line it removes.

## Write it

One line per lesson in `lead.txt`:

```text
LESSON L-1: tests replace the function they're named for with a mock, so they pass with it broken; findings S2-04 S5-01 S7-03; existing rule CONTRIBUTING.md:58; guard check: a lint rule banning vi.mock of the module under test, in eslint.config.js
LESSON L-2: list endpoints check the team but not the note's owner; findings S3-02 F1-01; existing rule none; guard pattern: one loadNoteForUser() in src/notes/access.ts that every route calls, recorded in a new ADR
```

Then write `audits/<name>/lessons.diff`: a draft diff, in unified format, of the changes the lessons propose to the project's instruction files, lint config or ADRs. Don't apply it. The check doesn't read it, and the reply gives its path.

## Done when

Every lesson names its findings, its existing rule or `none`, and one guard; the check prints no `WEAK LESSON` or `NO LESSON`; and `lessons.diff` exists if any lesson changes a file.
