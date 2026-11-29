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

The current version is 0.1.6. Every version is tested with Claude Sonnet auditing and Claude Opus judging. The tests use small projects with proven planted problems, each built by an agent that never saw the skill's development runs.

**0.1.5.** It was built from where recorded audits lose problems. Of 75 misses, 63 were problems the reviewer had read past without raising, and verification never threw a planted problem away. Each change was tested on the step it changes:

| Change | Test | Result |
| --- | --- | --- |
| The script counts an inventory: dependencies used once or never, unused package entry points, unimported files, duplicate tests | 9 test projects, no model | All 21 planted problems of those kinds listed, and none of the traps |
| The script lists import cycles that exist at run time | The 9 test projects | Both planted runtime cycles listed, and all 3 type-only trap cycles left out |
| A fresh agent sweeps for repeats of each finding's cause | The sweep step alone, on a recorded audit whose lead had missed two repeats | Both found in 8 of 8 runs |
| Full audits on test projects | 2 runs | 15 and 16 of 18 planted problems, no false alarms |
| A real 37,600-line TypeScript backend, Standard | 1 run | All 307 files read and noted, 180 findings verified, 41 minutes, $35. Its one finding at the release bar was reproduced by hand |

**0.1.6.** It fixes what the real backend audit showed when read as evidence about the skill:

- **Library quotes.** The skill asked for proof from installed library code but gave no way to quote it, so the check rejected 9 such quotes and 10 findings had to be verified again. Library code is now quoted as `<package>@<version> <path>:<line>` and checked against the installed copy. A rejected Nodemailer quote from that audit now resolves to the installed file and matches.
- **Format slips.** A `FILE` line with a line range, a spot check marked `partly accurate`, or a note on a file outside the scope no longer fails the check.
- **The sweep is split across parallel agents.** One sweep agent had taken 11 of the audit's 41 minutes. This is expected to be faster but hasn't been measured.

The same audit showed weak tests being caught on real code: 59 test findings, 8 of them medium. So a planned step that breaks code and reruns tests wasn't built.

**0.1.3** was the last version compared whole against others, on a 3,397-line TypeScript monorepo with 18 planted problems, 4 of them at its own release bar, two runs each:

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

0.1.4 was compared the same way on a new project. It wasn't released: it failed its rules for lessons and Follow-up cost, and its differences from 0.1.3 were within what one version varies by from run to run (up to 4 planted problems). So whole-audit comparisons stopped there. Earlier versions were tested on single services: 0.1.1 on a 3,945-line Node service and 0.1.0 on a 4,100-line Python service. Each found 21 or 22 of 24 planted problems, against 18 to 20 with no skill.

**What to expect:** a plain request already finds most of the worst problems on a small project. The skill finds more of everything else, reads every file, and reports nothing it hasn't checked. One plain audit said it had read the whole codebase after skipping 6 files; no skill run has. On small projects it costs 10 to 20 times as much as a plain request. On the real 37,600-line backend, a Standard audit cost $35 and took 41 minutes. It still sometimes misses a test that can't fail, and its lessons for a repeated mistake are unreliable when reviewers raise every instance themselves. See [evals/audit-receipts/RESULTS.md](../../evals/audit-receipts/RESULTS.md) for the full tables, the corrections made while measuring, and the limits.

## How it was measured

[docs/BENCHMARKING.md](../BENCHMARKING.md) explains the method. [evals/audit-receipts/](../../evals/audit-receipts/) holds the fixtures, their proofs, the runner, and the plan written before any run.

## Credits

The threat model and coverage sections follow how security firms such as [Trail of Bits](https://github.com/trailofbits/publications) write up audits.
