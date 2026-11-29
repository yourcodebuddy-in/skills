# Audit Receipts

**Whole-codebase audits that show their receipts.**

An audit skill for AI agents, for any language or kind of project. It reads every file, checks each finding against the code before reporting it, and scores each area of the codebase with the finding IDs behind every point lost. It covers bugs, security, design, dead and duplicated code, tests, docs that don't match the code, dependencies, config and CI, and the project's recorded decisions, and proposes guards against mistakes it finds repeated. Use it when you want to know how well a repo, package or service is written, or whether it's ready to build on, or to recheck an earlier audit after changes. For one change or pull request, a review skill fits better.

From an audit of a test project:

```markdown
**Not ready to build on yet: the structure and tests are good, but four defects found and reproduced here must be fixed first, and the documented login lockout does not exist.**

| Area | Score | Why it isn't 10 |
| --- | --- | --- |
| Fees and payments | 3/10 | a provider error mid-batch charges cards repeatedly on every tick (F3-01, -3); wrong amounts in patient texts such as $12.5 (F3-03, -2); ... |

### F3-03: format_money does not zero-pad the cents, so 1205 cents prints "$12.5"
`clinicbook/formatting.py:13` · bug · Confirmed

- Code: `clinicbook/formatting.py:13` `return f"{symbol}{whole:,}.{cents}"`
- Proof: python3 -I -c "from clinicbook.formatting import format_money as f; print(f(1205,'USD'),f(1005,'USD'),f(1200,'USD'))" printed: $12.5 $10.5 $12.0
- Fix: format the cents as {cents:02d} and add test cases for 5, 1005 and 100 cents.

**Reconciled:** 68 findings raised, 23 merged as duplicates, 34 confirmed, 6 likely, 5 overstated. Every one is listed above.
```

## Install

```sh
npx skills add yourcodebuddy-in/skills --skill audit-receipts
```

Then ask in plain words, such as "audit this repo" or "how solid is this codebase?". The agent tells you the scope, the mode and the cost once, and waits for a go-ahead.

**Requirements:** git, a shell and Python 3. It runs on any agent host: it relies on capabilities such as subagents and waiting for them, not on one host's tools, and says what to do where a host lacks one. Without subagents, the agent reviews each part itself, and says so in the report.

## How it works

Agents fail at audits in known ways. The skill answers each with something a script checks, not a promise:

| Problem | What the skill does |
| --- | --- |
| Saying files were read when they weren't | A script lists every tracked file, leaving out vendored, generated and installed files with the reason for each, and splits the rest into parts a reviewer can read whole. Every file needs a note from its reviewer saying what it does and what was checked, and a few notes, chosen from the commit so no reviewer knows which, are checked against their files by another agent |
| One reading misses bugs at random | One reviewer per part, plus reviewers that follow 3 to 8 flows across the whole system, such as "can a request reach another tenant's data?", written as questions so they don't steer the reviewer |
| Confident findings the code disproves | Every finding goes to a fresh agent that tries to disprove it. Refuting one needs a quote of the code that disproves it |
| Invented code | The script checks every quoted line against the file at the audited commit |
| Severity rated by the agent's own idea of serious | Each point of the project's own release bar is copied into the audit, and a finding at the bar names the point it meets and needs proof: a failing test, a command and its output, or a quote from the installed library. Only a verifier changes a severity, and only with a reason. A gap that matters only for planned work is `low` at most |
| Mechanical facts a reader skims past | The script counts them: dependencies used once or never, package entry points nothing imports, unimported files, tests with the same body, and import cycles that exist at run time. The lead checks each and raises those that hold |
| The same mistake fixed once and made again | After verification, a fresh agent searches the repo for more of each finding's cause, saying what it searched for each, and each mistake found more than once gets a proposed guard, such as a lint rule or a shared helper, or a reason for none. Nothing is applied |
| Findings lost between the notes and the report | The report is generated from the saved notes by the script, and ends with a count that reconciles every finding raised |
| Instructions planted in the repo | Everything in the repo is data. The audit changes nothing, and runs code only in a throwaway copy |

Three modes: Quick (one reviewer per part), Standard (adds the flows and lessons, and is the default) and Deep (three reviewers on the most-changed parts, and a system reviewer for layering, cycles and contracts across packages). A verifier from another model family is used only if you offer one, since it sends your code to that vendor.

**Follow-up**, at any depth, audits only the files changed since an earlier audit, and says for each earlier finding and lesson whether it's fixed, partly fixed or still there. Its measured runs cost $4.50 to $5.56, about 60 to 70% of a full audit, and worked for 9 to 14 minutes.

## Results

Each version is tested on a small project with proven planted problems, built by an agent that never saw the skill's development runs, with Claude Sonnet auditing and Claude Opus judging. Version 0.1.3 was tested against 0.1.1 and no skill on a 3,397-line TypeScript monorepo with 18 planted problems, 4 of them at its own release bar, with two runs each:

| On the unseen fixture | No skill | 0.1.1 | 0.1.3 |
| --- | --- | --- | --- |
| Planted problems found | 27 of 36 | 34 of 36 | 33 of 36 |
| At the bar | 8 of 8 | 8 of 8 | 8 of 8 |
| Other real problems found | 19 | 88 | 76 |
| False alarms and invented claims | 0 | 2 | 0 |
| Traps reported as problems | 0 of 12 | 2 of 12 | 0 of 12 |
| Severity too high or too low | 1 of 51 | 7 of 171 | 5 of 140 |
| Lesson for the repeated mistake | 0 of 2 | 0 of 2 | 2 of 2 |
| Time and cost per audit | 3.5 min, $0.61 | 17 min, $7.64 | 19.1 min, $7.46 |

0.1.3 failed two of the eight release rules written before the run, by the letter: the broken docs promise was rated at the bar in both runs but under a different point of the fixture's overlapping bar than the answer key's, and Follow-up called 15 of 18 earlier plants right where the rule asked for 90%, two of the misses being plants the earlier audit never found. Both were traced to the answer key and the measure, and the maintainer released it. Follow-up's run took 31 minutes, 22 of them two hung model requests. 0.1.5 wasn't put through another whole-audit comparison, since two runs a version can't show differences this small. Each change was tested on the step it changes: the inventory lists all 21 planted problems of its kinds on 9 projects and none of the traps, and a fresh sweep agent found in 8 of 8 runs the repeats a lead had missed. Earlier versions were tested the same way: 0.1.1 on a 3,945-line Node service and 0.1.0 on a 4,100-line Python service, each finding 21 or 22 of 24 planted problems against 18 to 20 with no skill.

**What to expect:** a plain request already finds most of the worst problems on a small project. The skill finds more of everything else, reads every file, and reports nothing it hasn't checked. One plain audit said it had read the whole codebase after skipping 6 files; no skill run has. It costs 10 to 20 times as much, and still sometimes misses a test that can't fail. The projects were 2,700 to 6,000 lines. Expect more time and cost on a real codebase, and results that may differ. See [evals/audit-receipts/RESULTS.md](../../evals/audit-receipts/RESULTS.md) for the full tables, the corrections made while measuring, and the limits.

## How it was measured

[docs/BENCHMARKING.md](../BENCHMARKING.md) explains the method. [evals/audit-receipts/](../../evals/audit-receipts/) holds the fixtures, their proofs, the runner, and the plan written before any run.

## Credits

The threat model and coverage sections follow how security firms such as [Trail of Bits](https://github.com/trailofbits/publications) write up audits.
