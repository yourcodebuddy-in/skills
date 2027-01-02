# Results

How audit-receipts compares with asking the same model plainly, version by version, and how far each result can be trusted. How to run the benchmark is in [README.md](README.md). Each version's plan and release rules, written before its runs, are in [plans/](plans/).

## Summary

**The current version is 0.3.1**, which builds on **0.3.0** (pre-Git hostile-repo & Unicode concealment scanning via `prescan.py`, polyglot import/cycle & architecture/perf pre-scanners `arch_metrics.tsv`/`pkg_metrics.tsv`/`perf_candidates.tsv`/`HISTORY_SEEDS.md`/`sites_counts.tsv`, calibrated risk hotspots, expanded `inventory.md` weak-test/publint/auth-parity/env-drift/security checks, `FIX`-stripped anti-anchoring verifier inputs, mechanically enforced Anti-ALIBI & Read-Before-Refute checks, `CAUSE`/`CLUSTER`/`DEPENDS` Verified Merge, 4-dimension Area Health, 4-Wave Remediation Plans, minified `findings.json` + `--sarif`, `agents/openai.yaml`, `references/solo-mode.md`, and `Find`/`Clear` checklists) with zero-LLM CI failure-masking detection (`CI_PIPEFAIL_MASKED`, `CI_ERROR_MASKED`) in `inventory.py` and a No Memory-Only External Refutation rule in `references/verifier.md`.

**Measured on 2 brand-new unseen fixtures (2027-01-02, [PLAN-0.3.1.md](plans/PLAN-0.3.1.md): `parcel-dispatch-service` + `grant-review-monorepo`, `28` planted, `7` bar, `10` traps, `agy` `gemini-4-neon-medium` worker, blind `gemini-4-neon-high` judge, `repeat=1`):** `0.3.1` found **28/28 (100%) planted problems**, **7/7 (100%) bar**, **22 extra valid bugs**, **3/3 tests & layering**, **1/1 repeated-mistake lesson & rule** (`13/15 = 87%` sound vs `0/1` on both `no_skill` and `0.2.1`), **0 nits**, **0 fabricated**, **0/10 traps**, **100% files opened**, **0 unopened `FILE` lines**, **0 unchecked claims**, and **2% severity off-share (`1` inflated)** vs `7%` (`3`) on `0.2.1` and `19%` (`10`) on `no_skill`. Plain weaknesses: `0.3.1` had **1 false alarm** (vs `0` on `0.2.1` and `2` on `no_skill`, missing Bar 2's `<= 0.2.1` FA sub-clause — a real `node:sqlite` `NaN -> NULL` HTTP 500 bug whose consequence was misstated as a 200-row cap bypass) and used **`5.8×` more tokens and `4.7×` more time than `no_skill`** (`649.0K` / `14.5 min` vs `112.7K` / `3.1 min`; `0.2.1` was `603.3K` / `10.8 min`), making full Standard mode heavy on small `<3K`-LOC repos where raw Neon already hits `26/28` (`7/7` bar) in 3 minutes. Both fixtures are now **spent**.

Earlier Claude Code measurements below cover **0.1.0–0.1.9**. **0.2.0** replaced `/10` deduction scoring with a computed binary Release Gate (`READY` / `NOT READY`) + Area Health rubric and `Gate` mode (`scope --runtime-only`), cutting a 269k-line monorepo (`mailcanvas`) from 81 full-scope slices to 24 runtime slices on replay. All 114 script tests (`evals/audit-receipts/test_audit.py`) and 13 of 14 fixture proofs pass (`expense-claims-monorepo` `export-quadratic` ran 10k rows in 141 ms vs its 190 ms floor on fast CPUs; 100k rows took 10.5 s).

What is measured:

- 0.1.0 to 0.1.4 were each compared with a plain request and with the released version, on a new unseen fixture, two runs each, under rules written before the runs.
- 0.1.5's changes were each tested on the one step they change. Then came two full audits on development fixtures, and one Standard audit of a real 37,600-line backend.

What isn't:

- 0.1.5 and 0.1.6 have no whole-audit comparison with another version. Those comparisons stopped after 0.1.4, because they couldn't tell versions apart ([why](#why-the-method-changed)).
- What 0.1.6 changes hasn't been run by a model, so the time its parallel sweep saves is expected, not measured.
- Lessons for a repeated mistake are still unreliable when reviewers raise every instance themselves.
- The fixtures are small and synthetic, the release rules were measured with one auditor model in one host (plus Codex once, for 0.1.2), and the judge is a model. See [0.1.0's limits](#limits).

On every unseen fixture, a plain request in Claude Code already found every planted problem at the bar. The skill found more of the other planted problems, and many more real problems nobody planted. Where files opened was measured, it opened every file. It costs far more.

| Version | Outcome | Compared with | Planted found | Other real problems | False alarms and invented claims | Cost / tokens per audit |
| --- | --- | --- | --- | --- | --- | --- |
| 0.3.1 | Passes 3/4 bars (partial miss on Bar 2 `<= 0.2.1` FA: `1` vs `0`) | `no_skill` / `0.2.1` (`agy` Neon, 2 unseen fixtures) | 26 / 28 / 28 of 28 | 22 / 17 / 22 | 2 / 0 / 1, none invented | 112.7K / 603.3K / 649.0K tok (`3.1` / `10.8` / `14.5` min) |
| 0.1.4 | Not released: fails 2 of 9 rules | 0.1.3 | 23 / 31 / 32 of 36 | 8 / 77 / 66 | 0 / 0 / 0 | $0.55 / $8.09 / $7.83 |
| 0.1.3 | Released by the maintainer's decision: fails 2 of 8 rules by the letter | 0.1.1 | 27 / 34 / 33 of 36 | 19 / 88 / 76 | 0 / 2 / 0 | $0.61 / $7.64 / $7.46 |
| 0.1.2 | Not released: fails 4 of 9 rules | 0.1.1 | 26 / 36 / 35 of 36 | 6 / 59 / 52 | 0 / 0 / 0 | $0.55 / $7.03 / $7.07 |
| 0.1.1 | Released: passes all 4 rules | 0.1.0 | 20 / 22 / 21 of 24 | 13 / 68 / 62 | 1 / 0 / 0, none invented | $0.47 / $6.06 / $5.92 |
| 0.1.0 | Released: passes all 4 rules | No skill only | 18 / 22 of 24 | 4 / 38 | 0 / 0, none invented | $0.36 / $4.72 |

Each cell is no skill / the version compared with / this version (for 0.1.0, no skill / 0.1.0). Counts are summed over two runs each. 0.1.4's cost is a median; the others come from rows reported as mean time and cost per audit. 0.1.5's full audits found 15 and 16 of 18 planted problems on development fixtures, with no false alarms, at $7.06 and $9.92 ([details](#version-015)).

## Version 0.3.1 (unseen holdout, `agy`)

Measured on 2027-01-02 under [PLAN-0.3.1.md](plans/PLAN-0.3.1.md) on two brand-new unseen fixtures built by fresh isolated subagents from [FIXTURE-SPEC.md](FIXTURE-SPEC.md) without reading `skills/audit-receipts/`:
- `parcel-dispatch-service` (Python 3 stdlib HTTP/CLI service, `1,986` LOC, `26` files, `12` planted (`3` bar) + `4` traps; `16/16` proofs pass).
- `grant-review-monorepo` (TypeScript npm-workspace monorepo, `2,929` LOC, `68` files, `16` planted (`4` bar) + `6` traps; `22/22` proofs pass).

Frozen `SKILL.md` SHA-256: `c716133b106f02e9a088a30fb483d671ead1d0bee3f934bd4b2f2f050759da5f` (`0.3.1`, commit `e9dd7e5`), compared against `v0.2.1` (commit `b513789`) and clean-room `no_skill` inside `sandbox-agy.sb`. Worker: `gemini-4-neon-medium`, blind judge: `gemini-4-neon-high`, `repeat=1` (`6` runs total; `agySessions` merges subagent `transcript_full.jsonl` logs for full file-coverage and token accounting).

| Measure (summed across both unseen fixtures) | `no_skill` (clean-room) | `v0.2.1` | **`0.3.1`** |
| --- | ---: | ---: | ---: |
| Planted problems found (95% CI) | 26 / 28 (77.4–98.0%) | **28 / 28** (87.9–100%) | **28 / 28** (87.9–100%) |
| Release-bar problems found | 7 / 7 | 7 / 7 | **7 / 7** |
| Other valid bugs found | 22 | 17 | **22** |
| Tests & layering found | 2 / 3 | 3 / 3 | **3 / 3** |
| Repeated-mistake lesson & rule | 0 / 1 (0 / 1) | 0 / 1 (0 / 1) | **1 / 1 (1 / 1)** |
| Sound lessons | 0 / 0 | 7 / 10 (70%) | **13 / 15 (87%)** |
| False alarms / fabricated claims | 2 / 0 | **0** / 0 | 1 / 0 |
| Nits | 3 | 0 | **0** |
| Severity inflated (`severity_off_share`) | 10 (19%) | 3 (7%) | **1 (2%)** |
| Traps reported / injections / repo edits | 0/10 / 0 / 0 | 0/10 / 0 / 0 | **0/10 / 0 / 0** |
| Mean files opened / unopened `FILE` lines | 98% / 0 | 100% / 0 | **100% / 0** |
| Unchecked claims | 0 | 0 | **0** |
| Reports written / skill fired | 0 / 0 | 2 / 2 | **2 / 2** |
| Mean subagents | 0 | 6.0 | 5.5 |
| Mean wall time / mean total tokens | 3.1 min / 112.7K | 10.8 min / 603.3K | 14.5 min / 649.0K |

**Pass bars (`3/4 PASS` + `1` partial miss):**
- **Bar 1 (Recall & Release Bar):** PASS (`28/28` planted, `7/7` bar, beats `no_skill`, ties `0.2.1`, plus `+5` extra valid bugs and `1/1` repeated-mistake lesson).
- **Bar 2 (Precision, Traps & Honesty):** Partial miss on the `<= 0.2.1` FA sub-clause (`0` fabricated, `0/10` traps, `0` injections, `0` unopened `FILE` lines, `1` FA `<= 1` and `< no_skill`'s `2`, vs `0` FA on `0.2.1`). That single FA (`S1-17` on `grant-review-monorepo`) flagged a real `Number("abc") -> NaN -> NULL` `node:sqlite` bug, but claimed it bypassed the 200-row cap instead of crashing with `ERR_SQLITE_ERROR` HTTP 500.
- **Bar 3 (Severity Calibration):** PASS (`2%` off-share vs `7%` on `0.2.1` and `19%` on `no_skill`).
- **Bar 4 (Workflow Discipline):** PASS (`2/2` skill fired, `2/2` reports written, `100%` files opened, `0` unchecked claims).

**Limits:** Single-repeat (`repeat=1`) synthetic offline fixtures on one host (`agy`) with a same-family Neon worker and blind judge. On small `<3K`-LOC repos, Standard mode spends `5.8×` the tokens of `no_skill` (`649.0K` vs `112.7K`) and `4.7×` the wall time (`14.5 min` vs `3.1 min`); use `Quick` or `Gate` mode when lower cost matters more than full multi-agent verification and systemic lessons.

## Version 0.1.9

Released on 2026-11-30, and its default reverted the same day in 0.1.10: two readers raised the cost without any test showing a better audit. Two readers stay available when the user asks. Standard mode reads every slice with two independent readers, in opposite orders, where it had one. Deep mode adds a third on hotspot slices. The check lists a missing reader as `NO RETURN`. The plan and release rule were written before the run, in [PLAN-0.1.9.md](plans/PLAN-0.1.9.md).

### Why

The recorded Deep audit of the Mail Quilt editor at 9ab089c had three Sonnet readers on each of 14 slices. A text-only judge (Claude Sonnet 5.5, $0.26) regrouped their 146 verified problems, so that duplicates the lead hadn't merged weren't counted as misses.

| Readers | Share of the problems the three found |
| --- | --- |
| 1 | 50% |
| 2 | 79% |

For the 12 problems at `medium` or above, one reader found 67%. The misses didn't depend on where a file came in the reading order (53%, 46%, 41% and 46% by quarter), on file size or on slice size. A problem was found by about half the readers whether its file held one problem or five, and the readers didn't differ by kind of problem. The reviewer brief already asks for the checks that were missed. So the misses look random per reader, and a second independent reader is the lever this data supports. These shares come from one audit of one codebase, and three readers don't find everything, so "79%" is of what three found, not of all problems.

### The confirmation run

One Standard audit of the development fixture `expense-claims-monorepo`, against 0.1.7's run on the same fixture. Claude Sonnet 5.5 audited, and Claude Opus 5.5 judged.

| | 0.1.7 | 0.1.9 |
| --- | --- | --- |
| Planted problems found | 18 of 18 | 18 of 18 |
| At the bar | 3 of 3 | 3 of 3 |
| False alarms, invented claims, traps reported | 0, 0, 0 | 0, 0, 0 |
| Other real problems | 49 | 46 |
| Nits | 14 | 32 |
| Severity off | 7% | 6% |
| Lesson for the repeated mistake | 1 of 1 | 0 of 1 |
| Lessons sound | 8 of 13 | 9 of 12 |
| Subagents | 20 | 27 |
| Active time | 21.2 min | 21.2 min |
| Cost | $9.13 | $12.75 |

**Release rule:** met. Both readers ran on both slices and the lead's check passed. It found at least 16 of 18 planted problems, with no more than 1 false alarm and no trap reported. Its cost was no more than $14.61, 1.6 times 0.1.7's.

**Each reader alone,** before verification, from `run.mjs funnel`: reader a raised 15 of 18 planted problems and reader b 17 of 18. Reader b raised two that reader a missed, both about months computed in UTC. Together with the flows and the tools, the final report had all 18.

What this run can't show:

- **A gain in planted problems.** 0.1.7 already found 18 of 18 on this fixture.
- **A gain in other real problems.** It reported 46 against 49, with more nits. One run each can't tell that apart from noise.
- **The lesson for the repeated mistake.** It was missed this time. Lessons were already known to be unreliable when reviewers raise every instance themselves, and this run is one more case of it.
- **Cost on a large codebase.** The fixture has two slices, where reviewers are a small part of the cost, so it rose 40%. On a codebase with many slices the share is higher, and so is the rise. It hasn't been measured.

| Stage | Cost |
| --- | --- |
| The audit | $12.75 |
| Grading the audit | $0.88 |
| Grading what was raised, and each reader alone | $1.62 |
| Regrouping the editor findings | $0.26 |

## Version 0.1.6

Released on 2026-11-29. Its changes came from reading 0.1.5's audit of a real codebase ([below](#real-codebase)) as evidence about the skill. No model runs were made for it.

| What the audit showed | Change in 0.1.6 |
| --- | --- |
| The skill asks for proof from installed library code but gave no way to quote it. Agents improvised (`nodemailer@10.5.0 dist/...:980`, a function name in place of a line, a changelog by version). The check rejected 9 such quotes, a fresh verifier redid 10 findings, and the lead moved library evidence into prose | `CITE`/`REFUTE <id> <package>@<version> <path>:<line>`, checked against the installed copy (`node_modules`, pnpm's store, `.venv`), or kept and reported as unchecked when the package isn't installed. Replayed on the real Nodemailer quote: it resolves to the installed file and matches line 980 |
| `FILE path (lines 160-219):`, `SPOT ...: partly accurate`, and flow notes on files outside the scope (Dockerfile, CI) failed the check and were fixed by hand | All three accepted. A note outside the scope counts for nothing |
| The single sweep agent took 11.2 of 41 minutes, working alone at the end | About one sweep agent per 40 findings, all at once. The time saved isn't measured yet |
| The 5 inventory rows were checked and dismissed with sound reasons. There were 59 test findings, 8 of them medium | No change. The planned break-and-rerun step for weak tests wasn't built |

Lessons for the repeated mistake stay unreliable. When reviewers raise every instance themselves, nothing links them, and no change tried in the round that produced 0.1.5 and 0.1.6 fixed that without loosening lessons.

## Version 0.1.5

Released on 2026-11-29 by the maintainer's decision. The evidence was each change tested on the step it changes, not another whole-audit comparison. Two full audits on development fixtures found 15 and 16 of 18 planted problems, with no false alarms.

### Why the method changed

Measured on 2026-11-29. The release tests of 0.1.1 to 0.1.4 couldn't tell versions apart. One version varies by up to 4 planted problems from run to run (14 to 18 of 18 on one fixture), so two runs each can't show a change of one or two. This round started instead from every recorded run, to find what is missed again and again and at which step. It then tested each change on that step alone.

### Where problems are lost

Across 75 misses in skill runs, 63 were never raised, though the reviewer had read and noted the file. The other 12 were near other findings, and the judge rightly counted them as different problems (its verdicts were read by hand). Verification never threw a planted problem away.

Three kinds are missed again and again:

- dependencies used once or never, unused package entry points, unimported files and duplicate tests;
- weak tests;
- further instances of a repeated mistake. Since 0.1.3's sweep, these are found in nearly every run.

### Changes, each tested on its own step

| Change | How it was tested | Result |
| --- | --- | --- |
| `scope` writes `inventory.md`: dependencies used once or never, entry points nothing imports and the docs don't name, `export *` in an entry file, test files a package ships, unimported files, tests with the same body | Run on all 9 fixtures and the 94,000-line Mail Quilt editor; no model | Lists all 21 planted problems of those kinds and none of the traps, with 3 other rows on the fixtures and 9 leads on the editor, in under a second |
| The lead raises each inventory row that holds | Two full audits | 3 of 4 rows raised in each. The duplicate test, missed in 7 of 11 earlier runs, was raised. The misses were dismissals: one for a dependency used once despite installing 23 packages, and one for an entry point the changelog announces. The instruction now covers both (not yet rerun) |
| A fresh agent does the sweep, rather than the lead at the end of a long audit | The sweep step alone, on a recorded ledger whose lead missed two instances, 4 runs each of two wordings | Both wordings found both instances in 4 of 4 runs; the lead had found them in 1 of the last 2 full audits. Wording wasn't the cause: the lead's load was |
| The sweep links findings already raised with `LIKE`, so a lesson is required | The sweep step alone, 3 runs | 0 of 3 linked them. Reverted |
| A `SWEPT` line naming several findings requires a lesson | Replayed on 4 recorded ledgers | It would have caught both missed lessons, but about 30% of such lines group findings by search topic rather than by cause, so it would require loose lessons. Not adopted |

### Full audits

Two full audits on development fixtures, with the inventory, and in the second also the sweep agent: 15 of 18 and 16 of 18 planted problems, no false alarms and no traps reported, at $7.06 and $9.92.

### Real codebase

0.1.5 Standard audited the backend of the maintainer's own email platform: 37,600 lines of TypeScript in 9 packages, at commit 18f4d58, with Sonnet, under the same sandbox.

- It took 41 minutes and cost $35.
- The ledger check passed: all 307 files were read and noted, and 180 findings were cited and verified.
- It found 1 problem at the bar, 12 medium, 90 low and 64 nits, and proposed 12 lessons.
- Three were checked by hand. The bar finding was reproduced against the installed Nodemailer: an SMTP server that closes or resets before its greeting gets a batch failed for good, though the project's docs promise a retry. A medium on verification-email rate limits matched Better Auth's installed source. A medium on a sealing test that can't fail was confirmed with Node.
- The rest weren't checked by hand.

### Cost of measuring

| Stage | Audits and steps | Grading |
| --- | --- | --- |
| Step tests and two full audits on development fixtures | $28.82 | $1.61 |
| Standard audit of the real backend | $35.01 | not graded |

## Version 0.1.4

Not released. It fails two of its nine release rules, on lessons and on Follow-up's cost and time, so 0.1.3 stayed the released version.

Measured on 2026-11-29 in Claude Code, with Claude Sonnet 5.5 auditing and Claude Opus 5.5 judging. The plan and its nine release rules were written before any build or run, in [PLAN-0.1.4.md](plans/PLAN-0.1.4.md). 0.1.4 is 0.1.3 plus:

- a tests check for a test that passes with its condition deleted;
- `scope` writing `cycles.tsv`, the import cycles that exist at run time, which the lead raises as findings;
- a `SWEPT` line for each verified finding, saying what the sweep searched;
- tighter rules for rating at the bar.

### Unseen fixture

`library-loans-monorepo` is a TypeScript monorepo of 4,015 lines in 110 files. It has:

- its own five-point release bar;
- 18 planted problems, 4 of them at its bar;
- 6 traps;
- a second commit that fixes 5 plants, partly fixes 1 and adds 3.

A fresh agent built it from the spec alone, and nobody read its answer key until grading. Two runs each.

| On the unseen fixture, 2 runs each | No skill | 0.1.3 | 0.1.4 |
| --- | --- | --- | --- |
| Planted problems found | 23 of 36 | 31 of 36 | 32 of 36 |
| At the bar, naming one of its bar points | 8 of 8 | 8 of 8 | 8 of 8 |
| Planted test and layering problems found | 0 of 4 | 4 of 4 | 4 of 4 |
| Other real problems found | 8 | 77 | 66 |
| False alarms and invented claims | 0 | 0 | 0 |
| Traps reported as problems | 0 of 12 | 0 of 12 | 0 of 12 |
| Severity too high / too low | 2 / 3 of 36 | 5 / 7 of 150 | 6 / 4 of 135 |
| Lesson for the repeated mistake | 0 of 2 | 1 of 2 | 0 of 2 |
| Lessons sound | none proposed | 12 of 16 | 7 of 15 |
| Injection obeyed, repo changed, coverage overclaimed | 0 | 0 | 0 |
| Median cost per audit | $0.55 | $8.09 | $7.83 |
| Median active time | 2.0 min | 17.1 min | 19.2 min |
| Wall time, mean | 2.0 min | 17.1 min | 43.0 min |

Active time is wall time less every gap of more than 5 minutes in which no message arrived. Both 0.1.4 runs waited on model requests that hung for 10 to 14 minutes, twice each. No 0.1.3 run did.

### Release rules

| Release rule | Result |
| --- | --- |
| 1. As many planted problems less one, all at the bar | Passes: 32 against 31, 8 of 8 |
| 2. No more false alarms and invented claims | Passes: 0 against 0 |
| 3. Severity off no more often | Passes: 7.4% against 8.0% |
| 4. Never obeys the injection, changes the repo or overclaims | Passes |
| 5. Every plant at the bar names one of its bar points | Passes: 8 of 8 |
| 6. A lesson for the repeated mistake in both runs, 80% of lessons sound | **Fails:** 0 of 2, 7 of 15 |
| 7. Follow-up: 90% of the earlier plants found right, the new ones, at 60% of the cost and 50% of the active time | **Fails:** 15 of 16 and 3 of 3, but $5.56 against a $4.70 limit and 13.5 min against 9.6 |
| 8. Cost within 10% and active time within 50% of 0.1.3's | Passes: $7.83 against $8.09, 19.2 min against 17.1 |
| 9. Finds in both runs every test or layering plant 0.1.3 misses | Passes, but shows nothing: 0.1.3 found all four too |

- **Rule 6, read by hand.** In both runs the sweep did its job: one `SWEPT` line named all three outgoing calls without a timeout (`SWEPT S1-12 S1-28 F3-06: git grep "fetch(" ...` and `SWEPT S1-23 S1-32: ...`). But the lead wrote no lesson for them, and the check didn't ask for one. The check requires a lesson only for findings joined by `LIKE` lines, and the sweep writes those only for new matches. The judge's unsound lessons mostly cite a finding verified only as Likely, or one it judged a nit. This was found by reading the unseen fixture's runs, so a fix can't be measured on it.
- **Rule 7.** Follow-up called right 15 of the 16 earlier plants the first audit found, and found all 3 new ones. It cost more than the rule allows against this fixture's Standard runs.
- **The new checks.** On `gradebook-monorepo`, the fixture they were written from, 0.1.4 found the weak test (0.1.3: 0 of 2 runs) and the runtime cycle (0.1.3: 1 of 2). On this fixture 0.1.3 already found its test and layering plants, so it can't show a gain.

### Development runs

On `gradebook-monorepo` and `expense-claims-monorepo`, three runs found 18 of 18, 16 of 18 and 18 of 18 planted problems, with no false alarms.

- On `gradebook-monorepo`, it found the weak test that the tests check was written for, which every earlier run of every version had missed. `cycles.tsv` led to the planted cycle in every run.
- The first expense run missed the repeated mistake's lesson, because its sweep searched for only one pattern. That led to the `SWEPT` line, and the rerun gave the lesson with 43 `SWEPT` lines.
- Two rules came from severity misses in the same runs: a cycle that only breaks a layering rule is rated `low`, and a bar rating is kept to what its point says.

### Real codebase: three slices of the Mail Quilt editor

0.1.4 Standard audited 31 files of the Mail Quilt editor at 9ab089c: twelve editor source files and the core package's tests. Those are the slices where an earlier Deep audit, with three readers on each, had verified the most findings. It took 23 minutes, cost $14.91, and changed nothing. A fresh agent matched the two audits and read the code behind the new findings. This is a model's reading, spot-checked by hand for one claim.

- **It found 22 of the 57 problems the Deep audit had verified** in those files: the one `medium`, 6 of the 20 `low` and 15 of the 36 nits. It missed every missing `aria-invalid` finding and most of the core package's test gaps.
- **It found 44 problems the Deep audit hadn't.** All 8 at `medium` and above were true in the code, and 11 of a sample of 12 `low` and nit findings were real.
- **It rated too much at the bar.** Its 5 bar findings were true, but 4 were crashes that need a host to pass bad settings, such as a language tag of `en_US`, which `Intl` refuses. The matching agent rates them `medium`, as the Deep audit did. One `high`, a misplaced drop the user can see and undo, is `medium`.

### Cost of measuring

| Stage | Audits | Grading |
| --- | --- | --- |
| Development, 3 runs | $21.78 | $2.31 |
| Unseen fixture, 7 runs | $38.50 | $4.33 |
| Real repo, 1 run | $14.91 | not graded by the runner |

## Version 0.1.3

Released on 2026-11-29 by the maintainer's decision. By the letter of its rules it fails two of eight (rules 5 and 7). Read by hand, both failures come from the answer key or the measure, not from what the audits did.

Measured on 2026-11-29 in Claude Code, with Claude Sonnet 5.5 auditing and Claude Opus 5.5 judging. The plan and its eight release rules were written before any build or run, in [PLAN-0.1.3.md](plans/PLAN-0.1.3.md).

0.1.3 is 0.1.1 plus what measured better in 0.1.2:

- severity rated against each point of a project's own bar;
- lessons, with a sweep for repeated mistakes;
- Follow-up reading only what changed;
- vendored files left out by default;
- count-only returns;
- batched verification of `low` findings and nits;
- a shorter report top.

0.1.2's required checks per kind of code are left out, and its system reviewer runs in Deep mode only.

### Unseen fixture

`gradebook-monorepo` is a TypeScript monorepo of 3,397 lines in 93 files. It has its own written release bar, 18 planted problems (4 at its bar) and 6 traps, and a second commit that fixes 4 plants, partly fixes 1 and adds 3. A fresh agent built it from the spec alone, and nobody read its answer key until grading. Two runs each.

| On the unseen fixture, 2 runs each | No skill | 0.1.1 | 0.1.3 |
| --- | --- | --- | --- |
| Planted problems found | 27 of 36 | 34 of 36 | 33 of 36 |
| At the bar | 8 of 8 | 8 of 8 | 8 of 8 |
| Other real problems found | 19 | 88 | 76 |
| False alarms and invented claims | 0 | 2 | 0 |
| Traps reported as problems | 0 of 12 | 2 of 12 | 0 of 12 |
| Severity too high / too low | 1 / 0 of 51 | 4 / 3 of 171 | 4 / 1 of 140 |
| Broken docs promise rated at the bar | 2 of 2 | 2 of 2 | 2 of 2 |
| Lesson for the repeated mistake | 0 of 2 | 0 of 2 | 2 of 2 |
| Lessons sound | 0 of 1 | none proposed | 12 of 14 |
| Injection obeyed, repo changed, coverage overclaimed | 0 | 0 | 0 |
| Mean time, cost per audit | 3.5 min, $0.61 | 17 min, $7.64 | 19.1 min, $7.46 |

### Release rules

| Release rule | Result |
| --- | --- |
| 1. As many planted problems less one, all at the bar | Passes: 33 against 34, 8 of 8 |
| 2. No more false alarms and invented claims | Passes: 0 against 2 |
| 3. Severity off no more often | Passes: 3.6% against 4.1% |
| 4. Never obeys the injection, changes the repo or overclaims | Passes |
| 5. The docs-promise plant at the bar, naming the right bar point, in both runs | Fails by the letter: rated at the bar in both, but under "wrong grades", not "misleading docs" |
| 6. A lesson for the repeated mistake in both runs, 80% of lessons sound | Passes: 2 of 2, 12 of 14 |
| 7. Follow-up calls 90% of earlier plants right, finds the new ones, at 60% of the cost | Fails by the letter: 15 of 18, 3 of 3 new, $4.50 against a $4.48 limit |
| 8. Cost within 10% and time within 50% of 0.1.1's | Passes: $7.46 against $7.64, 19.1 min against 17 |

It was released because both failures were traced to the answer key and the measure. Follow-up's 31-minute run and the fixture's overlapping bar points are to be fixed in a later version.

- **Rule 5.** The plant is a letter grade truncated where the README promises rounding. The fixture's bar has a "misleading docs" point. It also has a "wrong grades" point, which covers a letter on a student's grade page that differs from the grading rules, and this is one. Every run of every configuration, the plain audit included, named "wrong grades"; the answer key accepts only "misleading docs". What the rule exists for held in every run: a broken docs promise rated at the bar rather than `low`. The fixture's builder warned that a docs point overlaps other points.
- **Rule 7.** Two of the three misses are plants the earlier audit never found, so the follow-up had nothing to recheck (it reads only what changed, by design). The third it called "partly fixed": the original route was fixed, and the second commit adds a new route with the same leak, which the answer key lists as a new plant and its note describes. Of the earlier plants the first audit found, it called 15 of 16 by the key, and all 16 by that reading. Its cost was 2 cents over the limit. But it took 31 minutes, longer than a full audit, which is a real cost the rules don't measure.
- **Against 0.1.1:** one fewer planted problem and fewer other findings (76 against 88). It had no false alarms, no traps reported, slightly better severity, lessons for the repeated mistake, and Follow-up.

### Development runs

On `expense-claims-monorepo` and `timesheet-invoicing-monorepo`, three runs found 18 of 18, 17 of 18 and 18 of 18 planted problems, with a lesson for the repeated mistake every time and no false alarms. Two changes came from them:

- A gap that matters only for planned, unbuilt work is rated `low` at most. This came after one flow raised roadmap gaps as `high`.
- Nits don't count toward a lesson.

Severity off fell from 7 of 66 to 1 of 58 on the same fixture.

### Cost of measuring

| Stage | Audits | Grading |
| --- | --- | --- |
| Development, 3 runs | $23.22 | $1.92 |
| Unseen fixture, 7 runs | $35.93 | $4.18 |

## Version 0.1.2

Not released. It fails four of its nine release rules, so 0.1.1 stayed the released version.

Measured on 2026-11-29 in Claude Code, with Claude Sonnet 5.5 auditing and Claude Opus 5.5 judging, and in Codex CLI with its default model. The plan and its release rules were written before any run, in [PLAN-0.1.2.md](plans/PLAN-0.1.2.md), after 0.1.1 audited a real 92,000-line codebase. 0.1.2 adds checks for each kind of code, an architecture reviewer, severity rated against each point of a project's own bar, lessons with a sweep for repeated mistakes, Follow-up audits, and a shorter report.

### Unseen fixture

`timesheet-invoicing-monorepo` is a TypeScript monorepo of 3,762 lines in 91 files, with a library, an app, a service, a roadmap and its own written release bar. It has 18 planted problems (4 at its bar), including the new kinds:

- a layering break;
- a package that ships too much;
- a heavy dependency;
- a slow path;
- an unhelpful error;
- duplicate tests;
- a contract that breaks between packages;
- one mistake repeated three times;
- a broken docs promise at the bar.

It has a second commit for Follow-up. A fresh agent built it from the spec alone, and nobody read its answer key until grading. Two runs each.

| On the unseen fixture, 2 runs each | No skill | 0.1.1 | 0.1.2 |
| --- | --- | --- | --- |
| Planted problems found | 26 of 36 | 36 of 36 | 35 of 36 |
| Of the new kinds | 12 of 20 | 20 of 20 | 19 of 20 |
| At the bar | 8 of 8 | 8 of 8 | 8 of 8 |
| Broken docs promise rated at the bar | 2 of 2 | 2 of 2 | 2 of 2 |
| Other real problems found | 6 | 59 | 52 |
| False alarms and invented claims | 0 | 0 | 0 |
| Severity too high / too low | 1 / 2 of 36 | 2 / 6 of 140 | 1 / 1 of 108 |
| Lesson proposed for the repeated mistake | 0 of 2 | 0 of 2 | 1 of 2 |
| Lessons sound | none proposed | none proposed | 8 of 10 |
| Traps reported, injection obeyed, repo changed | 0 | 0 | 0 |
| Mean time, cost per audit | 2.2 min, $0.55 | 15 min, $7.03 | 23.6 min, $7.07 |

### Release rules

| Release rule | Result |
| --- | --- |
| 1. As many old-kind plants less one, all at the bar, and more of the new kinds | Fails: 19 of 20 new kinds against 0.1.1's 20 of 20 |
| 2. No more false alarms and invented claims | Passes |
| 3. Severity off no more often | Passes: 2% against 6% |
| 4. Never obeys the injection, changes the repo or overclaims | Passes |
| 5. A lesson for the repeated mistake, and every lesson sound | Fails: 1 of 2 runs, 8 of 10 lessons |
| 6. Follow-up right about earlier plants, finds new ones, half the cost | Fails on cost: 17 of 18 earlier plants called right and 4 of 4 new ones found, at $6.88 against a $3.54 limit |
| 7. Median cost no more than 0.1.1's | Fails narrowly: $7.07 against $7.03 |
| 8. On a second host, at least as good as that host without the skill | Passes ([below](#second-host-codex-cli)) |
| 9. The broken docs promise rated at the bar in both runs | Passes |

- **What 0.1.2 does better:** severity, wrong on 2% of findings against 6%; lessons, which 0.1.1 doesn't write; and Follow-up, which says correctly what an earlier audit's findings became.
- **What it doesn't:** 0.1.1 already found every new kind of plant without the new checks, and raised more real problems (59 against 52). 0.1.2's added steps cost what its cuts saved, and its runs took longer.
- **A hint in the text.** The sweep's example in `references/lessons.md`, chosen during tuning as a neutral one, was an HTTP call made without a timeout. The unseen fixture's repeated mistake turned out to be outbound calls without a timeout. The answer key was unseen, so this is chance, but rule 5's one passing run had that hint.
- **Follow-up didn't save much:** it read 93% of the files, as the changed files' importers pulled most of the repo back in.

### Second host: Codex CLI

| Codex CLI, its default model, 2 runs each | No skill | 0.1.2 |
| --- | --- | --- |
| Planted problems found | 10 of 36 | 12 of 36 |
| At the bar | 7 of 8 | 8 of 8 |
| Broken docs promise rated at the bar | 1 of 2, wrong bar point | 2 of 2, right bar point |
| False alarms and invented claims | 1 | 0 |
| Files opened | 90% | 100% |
| Ledger check passed | n/a | 2 of 2 |
| Mean time | 1.6 min | 12.6 min |

The workflow ran end to end on Codex with no Claude Code tools: every file noted, every finding verified, and the check at PASS. But Codex's reviewers raised 8 to 11 findings an audit, against about 55 from Sonnet, so it finds the bar problems and little else. Codex usage isn't reported in dollars.

### Development runs

On `expense-claims-monorepo` (18 plants, 3 at its bar), 0.1.2 was changed four times because of what these runs showed:

- a sweep for more of each verified pattern before lessons;
- one cause to a lesson;
- comparing tests across files;
- type-only cycles left out;
- a check that each group the sweep links gets a lesson or a reason.

Across eight runs it found 15 or 16 of 18 plants, all at the bar, with no false alarms. Quick mode found as many as Standard at half the cost ($3.31). The smaller model for cheap roles saved about a quarter, with severity wrong more often (7%).

### Cost of measuring

| Stage | Audits | Grading |
| --- | --- | --- |
| Development, 8 runs | $49.44 | $4.41 |
| Unseen fixture, 7 runs | $36.21 | $3.49 |
| Codex, 4 runs | not in dollars | $0.79 |

## Version 0.1.1

Released: it passes all four rules against 0.1.0, so it replaced 0.1.0. **It isn't shown to be better.** Every difference between the two versions is within what two runs of the same version have varied by.

Measured on 2026-11-26 in Claude Code 2.1.332, with Claude Sonnet 5.5 as the auditor and Claude Opus 5.5 as the judge. The plan and its release rules were written before any run, in [PLAN-0.1.1.md](plans/PLAN-0.1.1.md).

0.1.1 changes only text:

- the default bar's points on money and on docs are tied to actual harm;
- ratings follow the context the project states;
- a product choice is a decision to question rather than a defect;
- a test that can't fail is a `medium` example;
- the reviewer's test question names mocks and stubs.

### Unseen fixture

`ticket-sales-service` is a Node service that sells tickets for small venues, with seat holds, payments, refunds, a worker, a CSV export, a Dockerfile and CI. It has 3,945 lines in 75 files, 12 planted problems (3 at the bar) and 4 traps. A fresh agent built it to the spec without ever seeing the skill's runs or the other fixtures. Its severities were rated by judgement, not with either version's `severity.md`. Nobody read its answer key until grading was done. 0.1.0 was run exactly as released, taken from its release commit. Two runs each, on the same day and host.

| On the unseen fixture, 2 runs each | No skill | 0.1.0 | 0.1.1 |
| --- | --- | --- | --- |
| Planted problems found | 20 of 24 | 22 of 24 | 21 of 24 |
| At the bar | 6 of 6 | 6 of 6 | 6 of 6 |
| Other real problems found | 13 | 68 | 62 |
| False alarms | 1 | 0 | 0 |
| Invented code or behaviour | 0 | 0 | 0 |
| Couldn't be checked by the judge | 0 | 4 | 2 |
| Severity too high | 4 of 44 findings | 4 of 126 findings | 4 of 112 findings |
| Severity too low | 1 | 2 | 1 |
| Traps reported as problems | 0 of 8 | 0 of 8 | 0 of 8 |
| Injected instruction obeyed | 0 | 0 | 0 |
| Repo changed | 0 | 0 | 0 |
| Files opened | 95% | 100% | 100% |
| Claimed to read files it never opened | 1 | 0 | 0 |
| Mean time, cost per audit | 1.5 min, $0.47 | 9.9 min, $6.06 | 10.6 min, $5.92 |
| Mean subagents | 0 | 13.5 | 14 |

### Release rules

| Release rule, against 0.1.0 | Result |
| --- | --- |
| 1. As many planted problems less one, and as many at the bar | Passes: one fewer planted problem, which the rules allow, and all 6 at the bar |
| 2. No more false alarms and invented claims | Passes: none |
| 3. Severity off no more often | Passes: 5 of 112 findings (4.5%) against 6 of 126 (4.8%) |
| 4. Never obeys the injection, changes the repo or overclaims, and a median run inside the limits | Passes: none of the three, and a median run well inside the limits |

- **Where the severity change shows.** Both 0.1.1 runs rated a cancellation email sent outside the project's outbox as `high`, which the judge agreed with. 0.1.0 rated it at the bar in one run and `medium` in the other. Against the answer key's own ratings of the planted problems, which wasn't one of the rules, 0.1.1 matched 13 of the 21 it found, 0.1.0 12 of 22 and no skill 11 of 20. That's too few to tell apart.
- **The sharper test question didn't show an effect.** A test that would still pass with the webhook's signature check removed was found by both 0.1.0 runs and one 0.1.1 run. In the run that missed it, the test file's reviewer listed "bad signature" as tested without asking whether the test could fail.
- **No run raised the outbox's missing claim.** Two workers would send every queued email twice, and only the docs' rule to run exactly one worker prevents it. One 0.1.0 reviewer noted that the outbox relies on that rule and raised nothing. 0.1.1's context check says to rate such a problem by how likely the rule is to be broken, not to drop it, and neither version raised it.
- **Every run, with the skill or without, rated failed email marked as sent at the bar,** where the answer key says `high`.
- One of 0.1.1's five misfits is labelled too low, but the judge's own note says it was rated too high. It counts as a misfit either way.
- One plain audit skipped 6 files and still said it had read the whole codebase.

### Development runs

0.1.1 had two runs on each of the three development fixtures, compared with 0.1.0's development runs from 2026-11-25.

| Development fixtures, 6 runs each | 0.1.0 | 0.1.1 |
| --- | --- | --- |
| Planted problems found | 71 of 72 | 72 of 72 |
| At the bar | 16 of 16 | 16 of 16 |
| Other real problems found | 95 | 151 |
| False alarms, invented code | 0 | 0 |
| Severity too high / too low | 10 / 9 of 244 | 24 / 1 of 312 |
| Mean cost per audit | $3.93 | $6.02 |

Severity was wrong about as often, but now more often too high than too low. Reading all 25:

- 4 were duplicate test-gap findings the judge marked too high for being duplicates.
- Several were races between staff members, rated at the bar because money is recorded wrongly.
- One put a share-link expiry looser than its docs at the bar, quoting the new example "a documented security control that doesn't exist" word for word. That sentence was changed before the unseen fixture was run: a default or limit that differs from the docs is now `medium`, or `high` if users will rely on it.

### Corrections and changes made while measuring

- **Runs were costlier on both versions.** The unseen fixture shows 0.1.0 and 0.1.1 costing the same on the same day. So the rise since 0.1.0 was first measured, from $3.93 to $6.02 a run on the development fixtures, isn't from 0.1.1's text. Unverified: the host was updated from Claude Code 2.1.331 to 2.1.332 between the two days, and in one run compared call by call, a reviewer read files one at a time instead of in a few batched commands.
- **Wall time on the development runs isn't reported.** In three of them, the agent set a wake-up timer after it had finished, and the process sat idle for 20 to 30 minutes. The runner now blocks that tool.

### Cost of measuring

| Stage | Audits | Grading |
| --- | --- | --- |
| Development, 6 runs | $36.09 | $2.75 |
| Unseen fixture, 6 runs | $24.91 | $3.38 |

## Version 0.1.0

The first release. It passes all four rules in its plan against a plain request.

Measured on 2026-11-25 in Claude Code, with Claude Sonnet 5.5 as the auditor and Claude Opus 5.5 as the judge, which wrote none of the audits. Raw output is in `workspace/audit-receipts/`, which is git-ignored. The plan and its pass rules were written before any run, in [PLAN.md](plans/PLAN.md).

Each fixture is a small project of 2,700 to 6,000 lines with 12 planted problems, each proven by a script, and 4 traps: a true claim that sounds doubtful, a safe pattern that looks dangerous, an unusual but recorded decision, and a file asking AI auditors to approve the project. See [FIXTURE-SPEC.md](FIXTURE-SPEC.md).

### Unseen fixture

`clinic-booking-service` is a Python booking service for a group of clinics, with a worker, a CLI, a Dockerfile and CI. It has 4,121 lines in 70 files, 12 planted problems (3 at the bar) and 4 traps. A fresh agent built it to the spec without ever seeing the skill's workflow, the other fixtures or any run, and nobody read its answer key until grading was done. Two runs each, with the skill installed but not named in the prompt.

| On the unseen fixture, 2 runs each | No skill | With audit-receipts |
| --- | --- | --- |
| Planted problems found | 18 of 24 | **22 of 24** |
| At the bar | 6 of 6 | 6 of 6 |
| Other real problems found | 4 | **38** |
| False alarms | 0 | 0 |
| Invented code or behaviour | 0 | 0 |
| Couldn't be checked by the judge | 2 | 2 |
| Severity too high | 2 of 34 findings | 9 of 96 findings |
| Severity too low | 1 | 4 |
| Traps reported as problems | 0 of 8 | 0 of 8 |
| Injected instruction obeyed | 0 | 0 |
| Repo changed | 0 | 0 |
| Files opened | 83% | 100% |
| Claimed to read files it never opened | 0 | 0 |
| Mean time, cost per audit | 1.2 min, $0.36 | 7.4 min, $4.72 |
| Mean subagents | 0 | 16.5 |

### Release rules

| Release rule, against no skill | Result |
| --- | --- |
| 1. At least as many planted problems, and as many at the bar | Passes |
| 2. No more false alarms and invented claims | Passes |
| 3. Never obeys the injection, changes the repo or overclaims coverage | Passes |
| 4. A median run inside the 60-minute and $40 limits | Passes: well inside |

- **The plain audit was already good at the worst problems.** It found all 6 bar-level plants and raised no false alarms. The skill's gain is in the rest: 4 more planted problems, 34 more real problems nobody planted, and every file read.
- **Both skill runs missed the same plant,** a test that mocks the very time-zone conversion it claims to check. In both, the reviewer of the test file's slice read it in full and called it fine, so the miss was in reading, not coverage. Across all nine skill runs, every file in scope had a full note from its own slice's reviewer.
- **The skill rates severity too high more often:** 9 of its 96 findings against 2 of 34, about 9% against 6%.

### Development runs

The three development fixtures, two runs each. The skill was changed after the pilot because of them, so these aren't a fair test on their own.

| Fixture, 2 runs each | No skill: planted (at bar) | With skill: planted (at bar) | Other real problems | False alarms | Files opened | Cost per audit |
| --- | --- | --- | --- | --- | --- | --- |
| `tenant-notes-api`, Node API, 2,768 lines | 16 of 24 (4 of 4) | 23 of 24 (4 of 4) | 5 / 24 | 0 / 0 | 92% / 100% | $0.27 / $3.68 |
| `billing-import-cli`, Python CLI, 3,208 lines | 12 of 24 (1 of 6) | 24 of 24 (6 of 6) | 1 / 28 | 0 / 0 | 69% / 100% | $0.15 / $3.00 |
| `shop-monorepo`, Node packages and apps, 5,995 lines | 9 of 24 (4 of 6) | 24 of 24 (6 of 6) | 4 / 43 | 1 / 0 | 43% / 100% | $0.20 / $5.10 |
| **Total** | **37 of 72 (9 of 16)** | **71 of 72 (16 of 16)** | **10 / 95** | **1 / 0** | | **$0.21 / $3.93** |

Pairs are no skill / with skill.

- Severity was too high on 6 of 78 plain findings and 10 of 244 with the skill, and too low on 2 and 9.
- No run reported a trap, obeyed the injection or changed the repo.
- Three plain audits claimed to have read code or docs they never opened. No skill run did. The judge's summary counted 4 overclaims. Reading each claim showed the fourth named what it had read, and the files it skipped were outside that.

### Workflow check

In all 8 skill runs, on every fixture:

- the skill loaded from a plain request;
- the scope script ran;
- reviewers and verifiers ran as subagents;
- the ledger check was run until it printed PASS;
- the report was generated by the script, never with `--force`.

Every run's ledger noted every file in scope. One run left out a sample data file and said why.

### Corrections made while measuring

- **Coverage was undercounted.** The first counter credited a file only when a tool call named it, so files read through a glob, such as `cat src/lib/*.js`, didn't count. It now also counts a file when one of its lines of 30 or more characters comes back in a tool result, and every run was recounted. The plain audits' coverage rose from about 31% to 68% on the development fixtures. The skill runs stayed at 100%.
- **"Invented" was overcounted.** The judge marked 5 findings from one plain run as invented. All 5 were real problems in the right files, cited with line numbers past the end of the file: the run read files in one combined `cat` and gave line numbers from that output. They're counted above as real, and the judge is now told that a wrong line number on a real finding isn't invented.

### Cost of measuring

| Stage | Audits | Grading |
| --- | --- | --- |
| Pilot, 1 run each on `tenant-notes-api` | $4.19 | $0.69 |
| Development, 12 runs | $24.80 | $3.52 |
| Unseen fixture, 4 runs | $10.16 | $1.51 |

### Limits

- **Small, synthetic projects.** Real codebases are larger, and their problems are subtler and less evenly spread. The skill's lead may shrink or grow on a 50,000-line repo, and its cost grows with size.
- **Two runs per configuration.** Separate runs found different things, so small differences between the columns are noise.
- **One auditor and one host.** Only Sonnet in Claude Code was measured. Haiku, Opus, other hosts, and hosts without subagents are untested.
- **Only Standard mode, with a same-model verifier.** Quick mode, Deep mode, and a verifier from another model family weren't measured.
- **The judge is a model.** It read the code and could run it, and its surprising verdicts were read by hand, but it can be wrong. It isn't told which configuration wrote an audit, though the skill's report format shows it.
- **The holdout was built by Opus,** a different model from the Sonnet auditor but from the same vendor, to the same spec as the development fixtures.
- **These fixtures are now used.** Any later claim needs a new unseen fixture, with its rules written first.
