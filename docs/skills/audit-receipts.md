# Audit Receipts

**Whole-codebase audits that show their receipts.**

An audit skill for AI agents, for any language or kind of project. It combines deterministic codebase scripts (risk-weighted slicing, import cycles, dependency/surface/weak-test inventory, and consumer checks) with trust-boundary flows and independent code-cited verification, reporting an achievable binary **Release Gate** (`READY` / `NOT READY`) and **Area Health** rubric instead of an impossible `/10` deduction score.

It covers bugs, security, design, dead and duplicated code, tests, docs that don't match the code, dependencies, config and CI, and the project's recorded decisions.

**Use it** to learn how well a repo, package or service is written, whether it's ready to build on, or what changed since an earlier audit. For one change or pull request, a review skill fits better.

From an audit of a test project (updated to the 0.2.0 Release Gate + Area Health output format):

```markdown
**Release gate: NOT READY** — 4 release-bar blockers (2 high, 11 medium verified).

Not ready to build on yet: the structure and tests are good, but four defects found and reproduced here must be fixed first, and the documented login lockout does not exist.

## Area health

| Area | Gate | Health | Notes |
| --- | --- | --- | --- |
| Fees and payments | **Blocked** | Solid | F3-01 charges cards repeatedly on provider errors mid-batch; F3-03 drops zero-padding in patient texts ($12.5) |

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
| Saying files were read when they weren't | A script lists every tracked file and splits them into parts a reviewer can read whole. Vendored, generated and installed files are left out, each with its reason. Every file needs a note saying what it does and what was checked. Another agent checks a sample of notes against their files, chosen from the commit so no reviewer knows which |
| One reading misses bugs at random | One reviewer per part, plus reviewers that follow 3 to 8 flows across the system, such as "can a request reach another tenant's data?". Flows are written as questions so they don't steer the reviewer |
| Confident findings the code disproves | Every `bar`, `high`, and `medium` finding goes to a fresh verifier agent that tries to disprove it (`low` is opt-in via `--verify-low`; unchecked `low`/`nit` items are clearly tagged `(unchecked)` and cannot block release or justify `AREA` claims). Refuting a finding requires a code-cited `REFUTE` quote |
| Invented code | The script checks every quoted line against the file at the audited commit |
| Severity rated by the agent's own idea of serious | The project's own release bar is copied into the audit. A finding at the bar names the point it meets and needs proof: a failing test, a command and its output, or a quote from the installed library, which the script checks when the library is installed. Only a verifier changes a severity, and only with a reason |
| Mechanical facts a reader skims past | The script counts them: dependencies used once or never (`npm`/`pnpm`/`yarn`/`bun`), package entry points nothing imports, unimported files, duplicate and weak/skipped/self-mocking tests, and import cycles that exist at run time (with `tsconfig` aliases). The lead checks each and raises those that hold |
| The same mistake fixed once and made again | In Standard/Deep mode, fresh agents sweep the repo for repeats of verified `bar`+`high` findings (`gate`/`quick` skip sweeps by default; `--include-medium`/`--include-low` opt-in) and record what they searched. Each mistake found more than once gets a proposed guard, such as a lint rule or a shared helper, or a reason for none. Nothing is applied |
| Findings lost between the notes and the report | The report is generated from the saved notes by the script, and ends with a count that reconciles every finding raised |
| Instructions planted in the repo | Everything in the repo is data. The audit changes nothing, and runs code only in a throwaway copy |

## Modes

| Mode | What it adds |
| --- | --- |
| **Gate** *(default for pre-release / >20k LOC)* | `scope --runtime-only` (8k-line runtime slices), 0 flows on 1-slice repos / 2–3 critical trust-boundary flows on multi-slice repos, consumer checks, `bar`/`high`/`medium` verification only, zero spot-check or sweep tax (2 waves total) |
| **Quick** | One reviewer per slice, `bar`/`high`/`medium` verification only, no flows or sweep |
| **Standard** *(default ≤20k LOC)* | Full scope, flows, globally capped spot checks (≤15 files), `bar`+`high` variant sweep, and lessons |
| **Deep** | Standard, plus two readers (`a`, `b`) on risk-weighted runtime hotspots and a mandatory system reviewer (`SYS`) |

Ask for **two readers** to have every part read twice, independently. In one audit of a real codebase, one reader found half of what three found together, and two found 79%. It costs more: $12.75 against $9.13 on a test project. No test has shown that the whole audit is better for it.

A verifier from another model family is used only if you offer one, since it sends your code to that vendor.

**Follow-up**, at any depth, audits only the files changed since an earlier audit. It says for each earlier finding and lesson whether it's fixed, partly fixed or still there. Its measured runs cost $4.50 to $5.56, about 60 to 70% of a full audit, and worked for 9 to 14 minutes.

## What to expect

- **On a real codebase:** a Standard audit of a 37,600-line TypeScript backend read and noted all 307 files and verified 180 findings, in 41 minutes for $35, with one reader per part. Its one finding at the release bar was reproduced by hand.
- **Against a plain request:** in 0.1.0–0.1.7 measurements, a plain "audit this repo" already found most of the worst problems on a small project, while the skill found more of everything else, read every file in scope, and avoided false coverage claims (one plain audit said it had read the whole codebase after skipping 6 files; no skill run has) at 10 to 20 times the cost. In 0.2.0, `Gate` mode (`--runtime-only`) focuses slices on runtime code and verifies `medium+` by default to cut large-repo subagent cost by 4–6×, while still scanning tests deterministically in `inventory.md`.
- **Weak spots:** it still sometimes misses a test that can't fail. Its lessons for a repeated mistake are unreliable when reviewers raise every instance themselves, because nothing then links them.

## Results

The current version is **0.2.1**, which adds Bun `.bun/` and workspace prefix library resolution, bounded `:start-end` citation range checking, `audit.py slices`, `audit.py summary`, `audit.py check --pre-verify`, line-windowed cross-file `dedupe-candidates`, 10-finding default `sweep-plan` batches, per-package hotspot stratification on multi-package repos, JS regex-literal/JSX-safe test-body scanning, `bun.lock`/CSS `@import`/re-export/dynamic-import and cross-test/generated-manifest `inventory.py` fixes, `FINDING_ID_SHAPE` validation for hotspot/tool IDs, and sharded `prior.tsv` follow-up guidance (**not measured by a model run yet**; 108 script tests pass and 11 of 12 fixture proofs pass). Version **0.2.0** replaced the broken `/10` deduction score with a computed binary **Release Gate** (`READY` / `NOT READY`) + **Area Health** (`strong` / `solid` / `debt` / `risky`) rubric and stopping rule, added `Gate` mode (`scope --runtime-only`, 8k-line slices, skipping tests/docs sites/locale tables while still running $0 duplicate/weak-test inventory scans), eliminated tiny child-folder orphan slices, capped spot checks globally at 15 files (0 in `gate`/`quick`), skipped `low`/`nit` verification by default (`--verify-low` opt-in), narrowed default sweeps to `bar`+`high` in `standard`/`deep` (skipping sweeps in `gate`/`quick`), right-sized flows (0 on 1-slice repos, ≤3 in `gate`), added `pnpm-lock.yaml`/`yarn.lock` + `tsconfig` alias + deterministic weak-test scanning, put tiered model routing directly in launch prompts, and fixed 9 script validation bugs. Replayed on a 269k-line monorepo (`mailcanvas`), `scope --runtime-only` cut 81 full-scope slices (~119 Standard / ~147 Deep subagents, 157 spot checks) to 24 runtime slices (~35 Gate subagents, 0–15 spot checks); **none of 0.1.11–0.2.1 has been measured by a model run yet** (`expense-claims-monorepo` `export-quadratic` missed its 190 ms 10k-row floor at 141 ms on this CPU). Version 0.1.13 cut large-repo cost across `verify-plan`, `sweep-plan`, and `[tests]` slicing. Version 0.1.12 focused hotspot ranking on runtime source files, filtered flow notes out of slice spot-check inputs, added `sweep-plan --write-inputs`, and clarified waiting across blocking and reactive-wakeup hosts. Version 0.1.11 fixed Snyk's three security findings (secret redaction, opt-in title-only issue lookup, and keeping audit folders outside the repo by default) and cut large-repo orchestration overhead (dedicated hotspot slices, sharded `verify-plan --write-inputs`, `dedupe-candidates`, and direct `Understated` verifier upgrades). Version 0.1.10 restored one reviewer per part as the default. Version 0.1.9 made two readers the default; one audit of a test project with it was no better than 0.1.7's and cost 40% more ([details](../../evals/audit-receipts/RESULTS.md#version-019)). No version after 0.1.1 has passed a test against the version before it. Version 0.1.8 fixes three places where 0.1.7's instructions contradicted each other. Version 0.1.7 rewords 0.1.6 for clarity without changing any rule; one audit with the new text found 18 of 18 planted problems with no false alarms. Claude Sonnet audits and Claude Opus judges. The test projects have proven planted problems, and each was built by an agent that never saw the skill's development runs.

**0.1.5 and 0.1.6** were built from where recorded audits lose problems: of 75 misses, 63 were problems a reviewer read past without raising. Each change was tested on the step it changes, then confirmed with full audits:

| Change | How it was tested | Result |
| --- | --- | --- |
| A script lists dependencies used once or never, unused package entry points, unimported files and duplicate tests | 9 test projects, no model | All 21 planted problems of those kinds listed, and none of the traps |
| A script lists import cycles that exist at run time | The same 9 projects | Both planted runtime cycles listed, and all 3 type-only trap cycles left out |
| Fresh agents sweep for repeats of each finding's cause | The sweep step alone, on a recorded audit whose lead had missed two repeats | Both found in 8 of 8 runs |
| Installed library code can be quoted, and the script checks the quote | A rejected library quote from the real audit, replayed | It resolves to the installed file and matches |
| Full audits | 2 test projects, and the real backend above | 15 and 16 of 18 planted problems, no false alarms |

The sweep is now split across parallel agents, since one sweep agent took 11 of the real audit's 41 minutes. That should be faster but hasn't been measured.

**0.1.3** was the last version compared whole against others, on a 3,397-line TypeScript monorepo with 18 planted problems, 4 of them at its own release bar, two runs each:

| On the unseen project | No skill | 0.1.1 | 0.1.3 |
| --- | --- | --- | --- |
| Planted problems found | 27 of 36 | 34 of 36 | 33 of 36 |
| At the bar | 8 of 8 | 8 of 8 | 8 of 8 |
| Other real problems found | 19 | 88 | 76 |
| False alarms and invented claims | 0 | 2 | 0 |
| Traps reported as problems | 0 of 12 | 2 of 12 | 0 of 12 |
| Severity too high or too low | 1 of 51 | 7 of 171 | 5 of 140 |
| Lesson for the repeated mistake | 0 of 2 | 0 of 2 | 2 of 2 |
| Time and cost per audit | 3.5 min, $0.61 | 17 min, $7.64 | 19.1 min, $7.46 |

Whole-audit comparisons stopped after 0.1.4. One version varies by up to 4 planted problems from run to run, so two runs per version can't tell close versions apart. 0.1.4 failed its rules for lessons and Follow-up cost, and wasn't released. Earlier, 0.1.1 and 0.1.0 found 21 or 22 of 24 planted problems on single services, against 18 to 20 with no skill.

[evals/audit-receipts/RESULTS.md](../../evals/audit-receipts/RESULTS.md) has every table, the corrections made while measuring, and the limits.

## How it was measured

[docs/BENCHMARKING.md](../BENCHMARKING.md) explains the method. [evals/audit-receipts/](../../evals/audit-receipts/) holds the test projects, their proofs, the runner, and, in `plans/`, the plans written before each run.

## Credits

The threat model and coverage sections follow how security firms such as [Trail of Bits](https://github.com/trailofbits/publications) write up audits.
