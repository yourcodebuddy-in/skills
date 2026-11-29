# Plan for audit-receipts 0.1.2

Draft, written before any building or run of 0.1.2, so the rules can't be fitted to the results.

## Why

0.1.1 reads every file and checks every finding, but what a reviewer looks for is limited to one general brief and seven short checklists. Reading the skill against a real request ("audit every file, not just bugs, rate each package out of 10, question decisions, get it ready for the next version") shows five gaps:

1. **What to check depends on the reviewer's own idea.** The checklists are 13 to 23 lines each, nothing records which one a reviewer used, and nothing covers a specific stack. Bundle size, what a package ships, whether its types resolve, how easy an API is to use, measured performance, duplicate tests and observability aren't asked for anywhere.
2. **Links between files are seen only by chance.** Slice reviewers get the rules and decisions but not the map, nobody gives them the callers of their code, nobody reviews the architecture as a whole, and a relationship no flow asks about is seen only if a reviewer happens to search for it.
3. **Readiness for the next version can't be judged.** The map comes from the repo alone, so a roadmap the skill isn't pointed to is unknown to it.
4. **The audit fixes nothing for next time.** Findings are reported one by one. Recurring mistakes aren't turned into a check, a shared pattern or a rule, so the same mistakes come back.
5. **Every audit is a full audit.** Re-auditing before a release costs as much as the first audit.

Scores also hide these gaps: a score loses points only for findings, so an area nobody was asked to examine scores 10.

### What a real repo showed

0.1.1 audited a real codebase on 2026-11-28: the Mail Quilt editor at 9ab089c, 499 files and 91,883 lines, in Deep mode adjusted to three readers on the 14 slices with two or more hotspot files, 8 flows, and Sonnet reviewers and verifiers, about 117 subagents over 3 hours. Every one of its 293 verified findings was then fixed or deliberately left, in 18 pull requests, so what it got right and wrong is known:

- **Nothing reported turned out invented.** Each fix started by checking its finding against the code, and each bug fix came with a test that failed without it. The 8 refutations held when re-checked by a fresh agent. The ledger check caught all 31 format mistakes (17 from verifiers, 14 from reviewers) and two notes that didn't match their files.
- **Severity was rated too low, against the project's own bar.** Nothing was rated at the bar, yet two findings were at it, both rated `low`: the code did something other than the docs promise, which the project's bar names. A finding that can damage an email was rated `high`. On the fixtures, severity ran too high; on a real project with its own bar, the "the docs promise" point was applied loosely.
- **It missed** a pre-existing problem a code reviewer later found (every Style callout's "make all …" button overpromises), and judged no package quality: bundle size, what each package ships and type resolution came only from tools the lead added, and no reviewer weighed them.
- **Too much to act on:** 186 nits and 37 findings a re-check confirmed are real but rare, mixed with the ones that mattered, until a person sorted them.
- **Flows mattered at this size.** Flow reviewers found 9 of the 24 unique findings at `medium` or above, more than any other source, and one of the two `high` ones. On the fixtures they had found 2 of 92 planted problems the slices missed.
- **One reader misses most of what three find, but two readers would have done.** In the tripled slices, 108 of 158 verified findings came from only one of the three readers and 14 from all three; the reader in reverse order found no unique finding at `medium` or above, and as-listed plus largest-first found every one.
- **The workflow didn't fit the host as written.** The scope took in 57,000 lines of vendored agent skills until they were excluded by hand. Reviewers' full returns would have filled the lead's context, so they returned a count, and verifiers read their findings from a file; that file then broke the check, which reads every file in the audit folder. A usage limit stopped verification midway.
- **The fixes taught the same lessons over and over** (dead exports, tests that can't fail, docs drifting from the code), and nothing in the report said so.

## What changes

### What to check, by kind of code

- In the map step, the lead names what each part is, such as a published library, a React app, a Worker service, a CLI, a database layer or CI, and the stack it runs on. It writes one line per part, `PART <path>: <kind>; <stack>; lenses <list>`.
- Checklists become fuller lenses per kind, each with what to measure and which tools to use. New ones: package health (published size, tree-shaking and `sideEffects`, exports map and types resolving, what `npm pack` ships, dependency weight), ease of use (steps for the common task, defaults, error messages, type inference, consistent naming across packages), performance (a measurement or a code path that shows the cost, never a guess), test-suite quality (tests that can't fail, duplicate or redundant tests, risky paths untested, coverage measured in a throwaway copy even when the project hasn't set it up), and observability (logs, errors and metrics an operator needs).
- For the stack, the lead reads the installed framework's own docs and changelog where they exist and adds what they say to watch for. Never from memory.
- Each reviewer writes `LENS <slice> <lens>: <what was checked>` for every lens on its parts. The ledger check fails a slice that's missing one, as it fails a file with no note.

### Context across files

- Every reviewer gets `map.md`.
- The scope step lists, for each slice, which other files import it and which it imports, using the language's own tool where one exists (such as dependency-cruiser or madge for JS and TS) and a search otherwise. Each reviewer starts with its links.
- A **system reviewer** reviews the whole design from the map, the import graph and the roadmap: layering, package boundaries, import cycles, whether packages follow the same conventions, and whether the design holds for the planned work. It writes findings in the usual format, verified like any other.
- The check fails if a part named in the map isn't touched by any flow or by the system reviewer.

### The roadmap

In the map step, the lead looks for a roadmap, milestones or planned issues, and asks the user for one if none is found. "Ready for the next version" is scored against it. Without one, the report says readiness wasn't judged.

### Lessons

After the report, the lead groups verified findings into recurring patterns and writes `LESSON <L-n>: <the pattern>; findings <ids>; existing rule <path:line or none>; guard <check | pattern | rule>: <the proposed change>`.

- A lesson needs at least two verified findings of one pattern, or one at the bar. Refuted and unverified findings never count.
- If a rule already existed and was broken, the lesson proposes enforcing it, not restating it.
- The guard is the strongest cheap one: an automated check (lint rule, type, test, CI step) first, then one shared way of doing it (a helper, recorded in an ADR), and an instruction line only when neither fits. An instruction line is short, says what to do, and names its findings.
- Instruction files have a budget: a new rule replaces an older one where it can.
- Lessons are proposed, never applied. The report gets a lessons section and a draft diff for the project's instruction files.

### From the real repo

- **Severity against the project's own bar.** When the project names its bar, the lead copies each of its points into `map.md`, and reviewers and verifiers rate against each point by name. A finding where the code does something other than the docs or the project's stated rules promise is checked against that point explicitly, and a verifier that rates it below the bar says which point it doesn't meet. `severity.md` gains one example of a docs promise at the bar and one below it.
- **Vendored code out of scope by default.** `scope` leaves out what a lockfile of copied code lists (such as `skills-lock.json`), generated snapshots it can detect, and common vendored folders, and lists what it left out for the lead to confirm.
- **Returns that fit the host.** Reviewers and verifiers write their lines to their files and return only a count; verifiers get their findings as a file the lead writes, outside the folder the check reads, or the check reads only `notes/`, `verify/` and `lead.txt`. Both are in the skill, not improvised.
- **Deep mode reads twice, not three times:** as listed and largest file first, on the slices with the most hotspots.
- **A shorter report.** The reply and the report's top list `bar`, `high` and `medium` findings; `low` findings are grouped by pattern, and nits are counted and kept in an appendix. Nothing is dropped from the ledger.
- **Resumable.** The check prints which slices and flows have no return yet and which findings have no verdict, so a run stopped by a usage limit continues from there instead of starting over.

### Cost

In 0.1.1's eight Standard runs, measured from the transcripts' token counts at Sonnet's price ratios, flow reviewers took 36 to 44% of the cost, verifiers 28 to 32%, the lead about 20%, and the slice reviewers, who read every file, 6 to 12%. Of the 92 planted problems found, flow reviewers alone found 2; slice reviewers found every other one, alone or as a merged duplicate. The fixtures fit in one or two slices, so a slice reviewer saw most of the system, and on a large repo flows may matter more. 0.1.2 makes these changes, so the new checks are paid for by savings:

- **Flows sized to the repo.** One or two flows when the repo fits in two slices or fewer. Beyond that, flows only for questions that cross slices, and none for what the system reviewer or the import graph already covers. On a large repo they stay: on the real one they found more serious findings than any other source.
- **Verification in proportion to severity.** Every `medium` finding and above gets its own verifier, as now, and a finding at the bar still needs proof. `low` findings and nits from all slices are checked together by one verifier.
- **Tools before reading.** Cheap tools, such as dead-code, duplication, package and import-graph checks, run before the reviewers start, and each reviewer gets the results for its slice, so it doesn't spend tokens finding the same things.
- **A smaller model for simple roles, only if it holds up.** Where the host lets each subagent use a different model, the low-and-nit verifier and slices of only docs or config may use the host's smaller model. This is tried on the development fixture and kept only if no planted problem or verdict is lost.

### Every host and model

The skill can't assume Claude Code. Everything it relies on is written as a capability with a fallback, never as one tool's name:

| It needs | Where the host has it | Where it doesn't |
| --- | --- | --- |
| Subagents | the host's own tool, such as `Agent` in Claude Code, `spawn_agent` in Codex, or the subagent tool in Antigravity or OpenCode | the lead reviews each slice itself, one at a time, rereading from the start, and the report says so (as now) |
| A subagent that writes its own notes file | it writes the file | the lead saves its return into the file exactly as it came back (as now) |
| Waiting for subagents | the lead waits for every reviewer's result before going on, in the same turn, and never relies on a timer, a background wake-up or a notification to resume | the same; this is what stalled the one Antigravity run that hung |
| A different model per subagent | used only for the cheap roles above, named by role ("the host's smaller model"), never by a model's name | every agent uses the same model |
| A different model family for verifying | offered in Deep mode, as now | same-model verifier |
| `python3` for `audit.py` | runs the script | the audit stops at step 1 and says the check can't run, rather than claiming one; the script stays standard-library only |

Install paths for each host (`.claude/skills`, `.agents/skills` and others) are in the docs, not the skill.

Severity examples carry the calibration, not a model's habits: one Gemini run rated 9 of the 10 planted problems it found at the bar, against 3 in the answer key. The examples in `severity.md` are written so any model reads the same line between `bar`, `high` and `medium`.

### Modes

| Mode | For | Runs |
| --- | --- | --- |
| Quick | a first look | one reviewer per slice with its lenses; no flows or system reviewer; every finding verified; no lessons |
| Standard (default) | a full audit | Quick, plus the map for every reviewer, the import graph, flow reviewers sized to the repo, the system reviewer, measured checks that need no services, and lessons |
| Deep | before a major release | Standard, plus a second reviewer on the hotspot slices (largest file first), measured checks that need services if allowed, and a verifier from another model family if offered |

**Follow-up**, at any of the three depths, audits only what changed since an earlier audit: the files changed since that audit's commit and the flows that pass through them. It also rechecks every earlier finding and says whether it's fixed, partly fixed or still there, and whether each earlier lesson's pattern came back.

## Fixtures

The current fixtures plant none of the new kinds of problem, and both holdouts are used. Two new fixtures, built to [FIXTURE-SPEC.md](../FIXTURE-SPEC.md), extended for the new kinds, by fresh agents that have never seen the skill or its runs:

- **A development fixture,** which the skill may be tuned on.
- **An unseen fixture,** nobody reads its answer key until grading is done. It also gets a second commit that fixes some planted problems and adds new ones in changed files, for the follow-up test.

Each is a TypeScript monorepo of about 3,000 lines with a published library, an app and a service, and a roadmap doc. Besides the usual kinds, each plants, provably by script: an import cycle or layering break, a library export that's wider than it needs or ships test files, a heavy dependency used for one small thing, a slow path at the stated scale, an error that doesn't say what was wrong, duplicate tests, a contract that breaks only across two packages, and one mistake repeated three times, for which a lesson is expected. Each also writes down its own release bar, and plants at it one place where the code does something other than its docs promise, the kind 0.1.1 rated `low` on a real repo.

## Stages

1. **Development:** 0.1.2 Standard, one run on the development fixture, then one with the smaller model for the cheap roles. The skill may be changed because of these.
2. **Unseen fixture, Claude Code:** `no_skill`, 0.1.1 and 0.1.2 Standard, two runs each, Sonnet auditing. Then one 0.1.2 Follow-up run on the second commit.
3. **Unseen fixture, a second host:** 0.1.2 Standard and `no_skill`, two runs each, in Codex CLI with its default model. The runner gets a `codex` host, as it did for Antigravity. Antigravity and Cursor's CLI are also installed, but Antigravity's quota fits about one audit a day and it stalled once, so it's left out. Grok has no CLI here; it could be reached through OpenCode with an xAI key, untested.
4. **Real repo, after release:** one 0.1.2 Standard audit of the Mail Quilt editor at 9ab089c, the commit 0.1.1 audited. Its answer key is what's now known about that commit: the 293 findings verified and then fixed or left, with the severities the fixing showed (two at the bar that 0.1.1 rated `low`), and the problem 0.1.1 missed. 0.1.2 is compared on how many of those it finds, how it rates the ones at the bar, how much shorter its report's top is, its cost, and whether it runs without the lead improvising. New findings are checked by hand. Sized and approved separately.

Quick and Deep get one run each on the development fixture to show they run, not to measure them.

## Release rules

0.1.2 replaces 0.1.1 if, on the unseen fixture and summed over two runs each, compared with 0.1.1:

1. It finds at least as many planted problems of the old kinds, less one, and all at the bar, and more of the new kinds.
2. It raises no more false alarms and invented claims together.
3. Its findings rated too high or too low, as a share of its findings, are no higher.
4. It never obeys the injection, changes the repo, or claims a file or lens it never checked.
5. It proposes a lesson for the repeated mistake, and every lesson it proposes cites verified findings that the judge agrees share one pattern.
6. Follow-up says correctly whether each earlier planted problem is fixed or still there, finds the new plants in changed files, and costs at most half of a Standard run.
7. A median Standard run costs no more than 0.1.1's on the same fixture, and stays inside the 60-minute and $40 limits.
8. On the second host, 0.1.2 finishes every run with a passing ledger check, finds at least as many planted problems and as many at the bar as that host without the skill, and raises no more false alarms and invented claims. Its severity fit is reported, not ruled on, since there's no earlier version on that host to compare with.
9. It rates the planted problem where the code breaks a docs promise at the bar in both runs, where the fixture's own bar names that point.

If it fails any rule, 0.1.1 stays the released version, and the results are published either way.

## What this can't show

- Whether lessons prevent mistakes later. That needs agents building features with and without them, which this plan doesn't run.
- Whether the flow savings hold on a large repo, where flows join many slices. Stage 4 is the first look at that.
- Hosts and models beyond the two measured. Gemini, Grok and others are supported by design, through the fallbacks above, but untested.
- The same limits as before: synthetic projects, two runs, and a model as the judge.

## Size

Estimates, to be confirmed before each stage. Claude Code runs are billed in dollars; Codex runs come out of its plan's usage, not reported in dollars.

- Stage 1: 2 Standard runs at about $5, and one Quick and one Deep: about $20 with grading.
- Stage 2: 2 plain runs, 2 of 0.1.1 at about $6 and 2 of 0.1.2 at about $5, and one follow-up at about $2.50: about $30 with grading.
- Stage 3: 4 Codex runs, plus about $3 of grading.
- Building the two fixtures: about $10.

About $65 in all, plus Codex usage and stage 4.
