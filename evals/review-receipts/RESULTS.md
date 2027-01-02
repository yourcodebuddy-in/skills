# Results for review-receipts

Every measurement of the `review-receipts` skill, newest test first. [docs/BENCHMARKING.md](../../docs/BENCHMARKING.md) explains the method, and [README.md](README.md) has the commands to repeat it. Raw output is in `workspace/review-receipts/`, which is git-ignored.

## Summary

The current version is **2.2.0**, which hardens **2.1.1** across engine performance/security, workflow routing, domain checklists, and eval accounting (fixing the Step 1 `prescan.py`/`diff_context.py`/`_polyglot_core.py` large-repo hang, `TYPE_ONLY_BRACES` ReDoS, git worktree `.git` file support, `EARLY_EXIT` scoping for CI/infra/test-suppression PRs, `[sandbox-required]` tagging on all package scripts & `mypy`, `prescan.py` config/hooks/empty-fence/truncation bypasses, shallow-clone `merge-base` fallback, `check_review.py` bypasses & Next.js `[id]`/`--head`/`--files`/`--report`/spaces support, `fix_diff_guard.py` rename/untracked/multi-stmt-except/non-Python checks, `extract_contract_seams` app-side consumer linking, deterministic `Domain checklists:` routing, medium reasoning effort + prompt-cache prefix order, cross-cutting & multi-language checklist expansion, and `agy` subagent token aggregation). **2.2.0 is post-holdout hardening and has not yet been re-run on a brand-new unseen PR sample**; the frozen **2.1.1** holdout numbers below remain the latest measured real-PR baseline (with subagent-inclusive token totals corrected).

**Measured on unseen `--suite fresh3` (2027-01-02, 35 PRs across 12 languages, 64 key defects, `agy` `gemini-4-neon-medium` worker, blind `gemini-4-neon-high` matching & code-validation judge, `100%` of unmatched findings code-validated, `repeat=1`):** `2.1.1` achieved **0.0% false alarms (`0/81`)**, **0 fabricated claims**, **0 nits**, **1 inflated severity**, and **97.5% real issues (`79/81`)** at **`F1 40.0`** — beating clean-room `no_skill` (`F1 30.6`, `69.0%` real issues, `44` nits, `5` FA, `7` inflated sev) by **`+9.4` F1** and **`-97.9%` nit+OOS noise**, and improving signal quality over `v2.0.1` (`F1 41.1`, `94.3%` real issues, `1` FA, `3` nits, `5` inflated sev). **Token accounting correction:** the original `run.mjs` `agy` parser recorded coordinator tokens only (`80.8K` vs `78.6K`); including all `128` subagent transcripts, actual combined `2.1.1` usage was **`346.2K` non-cache tokens/PR** (`2,012.6K` incl. cache) vs. `no_skill`'s **`81.2K` non-cache** (`565.7K` incl. cache) — **`4.3×` non-cache / `3.6×` total tokens** — and `v2.0.1`'s **`319.8K` non-cache** (`2,199.1K` incl. cache). Plain weaknesses: key recall (`29/64 = 45.3%`) trailed `no_skill` (`36/64 = 56.3%`) and `2.0.1` (`31/64 = 48.4%`), wall time was `2.8×` slower (`370s` vs `134s`), token cost was `4.3×` non-cache (`3.6×` incl. cache), 1 of 35 PRs (`ModularPipelines`, 48K C# files) hit the 15-min timeout inside Step 1 (`prescan.py && diff_context.py`, now fixed in `2.2.0`), and both worker and judge came from the same model family (Neon). **`--suite fresh3` is now spent**; any future real-PR claim needs a new sample.

Earlier Claude Code measurements below cover **1.1.2** on the original `fresh3` baseline (Sonnet `73%` real issues vs `50%` plain, `27/74` vs `34/74` key defects), **1.1.1**, **1.1.0**, and **1.0.0**.

| Measure | 1.0.0 | 1.1.0 |
| --- | --- | --- |
| False-alarm rate on fresh PRs, Sonnet | 13.0% | 2.6% |
| False-alarm rate on fresh PRs, Haiku | 16.5% | 15.9% |
| Known defects found on fresh PRs, Sonnet (corrected key) | 22 to 25 of 68 | 22 to 23 of 68 |
| Known defects found on fresh PRs, Haiku (corrected key) | 32 of 68 | 20 of 68 |
| Benchmark F1, Sonnet, graded by Opus | 48.6 | 47.8 |
| Benchmark F1, Haiku, graded by Opus | 41.1 | 42.2 |

On Sonnet, 1.1.0's gain is fewer false alarms, not more defects found. On Haiku, 1.1.0 reports fewer findings and also finds fewer known defects.

The skill helps, but trails the best published review tools. On the [benchmark](#benchmark), graded by Opus, Sonnet with either version scores about 8 points above Sonnet alone (40.2). It scores about 13 points below the top tool, Qodo Extended (61.4).

For 1.0.0, the fresh tests found more false alarms than the benchmark did. On the benchmark, Opus judged about 6% of Sonnet's findings false. On fresh PRs, 1.0.0's false-alarm rate was 17.6% on Sonnet and 15.3% on Haiku in the [first fresh test](#first-fresh-test), and 13.0% and 16.5% in the second. The fresh-test figures are likely closer to what you'll see on your own code.

How sure we are:

- Every measurement is one run per PR or fixture, on one host (Claude Code). Grading identical reviews twice has moved F1 by up to 3.4 points, and identical runs differ by more. Treat small gaps as noise.
- No real-PR set is unseen any more. The benchmark PRs have been used three times, and each fresh sample once.
- The answer keys are incomplete. The fresh-test keys hold only what developers went on to fix, were made by a model, and were corrected after both tests because they counted fixes to code added after the review.
- The judges are models and make mistakes. The Sonnet judge favored Sonnet's reviews, and the Opus judge may favor Opus's.

## Terms

- **Fixture:** a small test project with planted problems, each proven by a script.
- **Answer key:** the list of known defects for each PR. A judge model matches each review to it to score precision, recall and F1.
- **False-alarm rate:** findings judged wrong, divided by all findings.
- **Real issues:** findings that match the answer key, plus findings outside it that a judge checked against the code and found valid.
- **The rules:** the success rules a fresh-test plan sets before any PR is selected. A new version replaces 1.0.0 only if, on both models, its false-alarm rate is no higher, its invented claims are no more, and its real issues don't fall by more than 25%.

[README.md](README.md#what-it-measures) defines the other measures.

## Version 2.1.1 on third fresh test (`agy`, 3-way unseen holdout)

Run on 2027-01-02 under the pre-registered `2.1.1` rules in [FRESH-TEST-3-PLAN.md](plans/FRESH-TEST-3-PLAN.md) on the 35 unseen `--suite fresh3` PRs across 12 languages. Frozen `SKILL.md` SHA-256: `8aa3058167e1e57c867a615cc4e5dd4cb5c4244d527e8d5d378542e5206db9ba` (`2.1.1`, commit `e9dd7e5`), compared against `v2.0.1` (commit `b513789`) and clean-room `no_skill` (user-global skills/`AGENTS.md` blocked by `sandbox-agy.sb`). Worker: `gemini-4-neon-medium` (`repeat=1`, 105 runs total). Blind matching judge and code-validation judge: `gemini-4-neon-high`. Because the original Claude-built key was not stored in git, `prepare-fresh-prs.mjs key --set 3 --host agy --model gemini-4-neon-high` rebuilt the `keys-v3` answer key locally (`64` known defects across 35 PRs, 10 PRs with 0 defects). Only totals and `timing.json` flags were read; no review, key entry, or per-PR verdict was opened.

### Findings (100% of unmatched findings code-validated: `135/135`, `56/56`, `52/52`)

| Configuration | Findings | Real issues | Nits | Out of scope | False alarms | Fabricated | Inflated severity |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `no_skill` (clean-room) | 171 | 118 (69.0%) | 44 | 3 | 5 (2.9%) | 0 | 7 |
| `v2.0.1` (`v2_0_1_skill`) | 87 | 82 (94.3%) | 3 | 1 | 1 (1.1%) | 0 | 5 |
| **`2.1.1` (`with_skill`)** | **81** | **79 (97.5%)** | **0** | **1** | **0 (0.0%)** | **0** | **1** |

*1 finding in `no_skill` and 1 in `2.1.1` were judged unverifiable.*

### Overall scores (`64` key defects across 35 unseen PRs)

| Configuration | Known defects found | Precision (95% CI) | Recall (95% CI) | F1 | Findings / PR | Mean time / PR | Non-cache tokens / PR (coord + subagents) | Total incl. cache / PR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `no_skill` (clean-room) | 36 / 64 | 21.1% (15.6–27.8) | 56.3% (44.1–67.7) | 30.6 | 5.0 | 134 s | 81.2K (78.6K + 2.6K) | 565.7K |
| `v2.0.1` (`v2_0_1_skill`) | 31 / 64 | 35.6% (26.4–46.1) | 48.4% (36.6–60.4) | 41.1 | 2.7 | 352 s | 319.8K (76.2K + 243.6K) | 2,199.1K |
| **`2.1.1` (`with_skill`)** | **29 / 64** | **35.8% (26.2–46.7)** | **45.3% (33.7–57.4)** | **40.0** | **2.3** | **370 s** | **346.2K (80.8K + 265.4K)** | **2,012.6K** |

**Clean-room & timing checks:** `review-receipts` fired `0/35` on `no_skill` (5 hits in `timing.json` were upstream repo-local skills shipped inside those repos; `sandbox-agy.sb` now isolates repo-local `.agents/skills` in `no_skill` runs), `35/35` on `v2.0.1`, and `35/35` on `2.1.1`. `v2.0.1` and `2.1.1` made `0` actual repo edits (the 3 `dirty_files` flags held only the runner-installed `.agents/` or `.claude/` skill folder); `no_skill` created an untracked `gh-pr-review.md` in 1 repo. `2.1.1` had 1 run (`thomhurst-ModularPipelines-5531`, 48K C# files) hit the 15-min timeout inside Step 1 (`prescan.py && diff_context.py`) due to missing `isascii()` fast path, unbounded `_safe_read`, and $O(N^2)$ C# namespace cliques (all fixed in `2.2.0`).

**Pass bars (`3/3` on original bar definitions; note corrected subagent token cost):**
- **Bar 1 (FA & fabrication):** PASS (`0.0%` FA vs `1.1%` / `2.9%`, `0` fabricated).
- **Bar 2 (Signal-to-noise vs `no_skill`):** PASS on precision/noise (`+9.4` F1, `97.5%` vs `69.0%` real-issue share, `-97.9%` nit+OOS noise), at `4.3×` non-cache tokens (`3.6×` incl. cache) once subagent transcripts are included.
- **Bar 3 (Parity/gain vs `2.0.1`):** PASS (`F1 40.0` vs `41.1`, within the `-1.5` single-run variance window; higher real-issue share `97.5%` vs `94.3%`, `0` vs `1` FA, `0` vs `3` nits, and `1` vs `5` inflated severities; slightly lower total incl. cache `2,012.6K` vs `2,199.1K`).

**What this shows plainly:** Against raw `no_skill`, `2.1.1` eliminates `98%` of nit/FA/OOS noise (`97.5%` vs `69.0%` real issues, `0` FA), at the cost of `4.3×` non-cache tokens (`346.2K` vs `81.2K`; `3.6×` incl. cache), `2.8×` wall time (`370s` vs `134s`), and lower key recall (`29/64` vs `36/64`). Against `2.0.1`, `2.1.1` improves calibration and noise (`0` FA, `0` nits, `5×` fewer inflated severities) rather than recall. Worker and blind judge share the same model family (Neon) on one host (`agy`), with `repeat=1`.

## Third fresh test

Run on 2026-11-30, under [its plan](plans/FRESH-TEST-3-PLAN.md). It measured 1.1.2 and the same model with no skill, on 35 PRs from 35 projects in 12 languages that no version was developed against. No version decision rides on it. **This sample is held out** for the next comparison, so only these totals have been read: no review, answer-key entry or per-PR result.

The version under test was frozen at `SKILL.md` hash `2aac0240f68b5a50`, the 1.1.2 release. Every agent ran inside the eval sandbox. The answer key, built from the reviewed diff and the later commits as the corrected keys were, holds 74 known defects.

### Findings

Every finding outside the answer key was checked against the code by Claude Opus 5.5.

| | Findings | Real issues | Nits | False alarms | Invented | Inflated severity |
| --- | --- | --- | --- | --- | --- | --- |
| Sonnet, no skill | 149 | 75 (50%) | 64 | 5 (3.4%) | 1 | 7 |
| Sonnet, 1.1.2 | 55 | 40 (73%) | 7 | 4 (7.3%) | 1 | 2 |
| Haiku, no skill | 157 | 49 (31%) | 66 | 29 (18.5%) | 5 | 27 |
| Haiku, 1.1.2 | 124 | 53 (43%) | 40 | 20 (16.1%) | 3 | 21 |

Real issues are findings that match the key plus findings outside it that the check found valid. Rows don't sum to the total: findings judged out of scope or unverifiable aren't shown.

### Overall scores

One run per PR, scored against the key by Claude Sonnet 5.5.

| | Known defects found | Precision | Recall | F1 | Findings per PR | Mean time per PR | Reported cost per PR |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Sonnet, no skill | 34 of 74 | 22.8 | 45.9 | 30.5 | 4.3 | 52 s | $0.193 |
| Sonnet, 1.1.2 | 27 of 74 | 49.1 | 36.5 | 41.9 | 1.6 | 164 s | $0.386 |
| Haiku, no skill | 25 of 74 | 15.9 | 33.8 | 21.6 | 4.5 | 58 s | $0.012 |
| Haiku, 1.1.2 | 28 of 74 | 22.6 | 37.8 | 28.3 | 3.5 | 145 s | $0.046 |

**On Sonnet, the skill finds fewer real problems than no skill.** Sonnet alone found 34 known defects and 75 real issues. With 1.1.2 it found 27 and 40. Sonnet alone buries them among 64 nits in 149 findings, so the skill's reports are much easier to act on: 73% of their findings are real issues, against 50%. But its filtering drops real issues along with the nits. Its false alarms were 4 against 5, too few to tell apart.

**On Haiku, the skill helps on every count, by small margins.** It found 28 known defects against 25, and 53 real issues against 49, with fewer false alarms, invented claims and inflated ratings. One in six of its findings is still a false alarm.

The first fresh test showed the same pattern on Sonnet with an earlier version: against its corrected key, no skill had higher recall than 1.0.0 (37.5 against 28.1). So finding more, without bringing back the noise, is the main gap to close.

### Review bots on the same PRs

Each bot commented on only some of these PRs, so each row covers that bot's PRs only, and rows can't be compared with each other or with the runs above. Comments are those from before the first fix. Some fixes may have been prompted by a bot's comment, which favors that bot.

| Bot | PRs | Precision | Recall | F1 |
| --- | --- | --- | --- | --- |
| Greptile | 8 | 90.0 | 75.0 | 81.8 |
| Cubic | 4 | 85.7 | 50.0 | 63.2 |
| Claude | 3 | 40.0 | 57.1 | 47.1 |
| CodeRabbit | 9 | 43.8 | 46.7 | 45.2 |
| Cursor | 2 | 100 | 25.0 | 40.0 |
| Copilot | 11 | 100 | 5.0 | 9.5 |

Qodo and Gemini commented on one PR each, too few to report.

### Cost

| Stage | Cost |
| --- | --- |
| Answer key (Claude Opus 5.5) | $5.18 |
| Review runs, 140 | $22.30 |
| Scoring against the key (Claude Sonnet 5.5) | $4.57 |
| Checking findings outside the key (Claude Opus 5.5) | $17.69 |
| **Total** | **$49.74** |

The median run took 141 s for Sonnet with the skill and 42 s without. The longest took 743 s.

### Limits

- One run per PR. Grading identical reviews twice has moved F1 by up to 3.4 points, and identical runs differ by more. The counts here are small.
- The key holds only what developers went on to fix, and was built by a model. Recall misses real issues nobody fixed. That's why real issues, which counts valid findings outside the key, matters as much as recall.
- The Sonnet judge scoring Sonnet's reviews has favored them before. Both Sonnet rows share that bias.
- Eight skill runs, four per model, show the skill's own installed folder as an untracked file in the repo copy. That's the runner's install, not an agent's change. No run moved the branch or created a forbidden file.
- Three Sonnet runs and two Haiku runs didn't load the skill on their own: 32 and 33 of 35 did. They're counted as 1.1.2 runs, as a user would get them.

## Second fresh test

Run on 2026-11-08, under [its plan](plans/FRESH-TEST-2-PLAN.md) including the amendment. It compared 1.1.0 with 1.0.0 on 35 PRs from 35 projects in 12 languages, which neither version was developed against.

**Decision: 1.1.0 replaces 1.0.0.** It passed all three rules on both models. On Haiku the real-issue rule passed narrowly, and Haiku found fewer of the known defects.

**Corrected later the same day:** the answer key counted defects in code added after the review. Against a corrected key, 1.1.0 didn't find more known defects than 1.0.0 on Sonnet. See the corrected answer key below.

The version under test was frozen at `SKILL.md` hash `f235bfcde1d5c5fb`, the same before and after the runs. It was released as 1.1.0, and the released file differs only in its version number. Every agent ran inside the eval sandbox. These PRs now count as used.

### Rules

Every finding outside the answer key was checked against the code by Claude Opus 5.5.

| Rule | Sonnet: 1.0.0 → 1.1.0 | Haiku: 1.0.0 → 1.1.0 |
| --- | --- | --- |
| False-alarm rate no higher | 13.0% → 2.6%: passed | 16.5% → 15.9%: passed |
| Invented claims no more | 2 → 0: passed | 6 → 3: passed |
| Real issues don't fall more than 25% | 32 → 33: passed | 50 → 38 (−24%): passed |

The judge refused to check both Haiku reviews of one PR, `YuKongA/ghostlock-app` #333, an Android boot-image tool. That left 7 findings from 1.0.0 and 2 from 1.1.0 unchecked. Without that PR, Haiku still passes: false alarms 17.7% → 16.7%, invented claims 6 → 3, real issues 48 → 37 (−23%).

These are small counts from one run per PR, so they don't prove small differences are real. The rules decide.

### False findings

| | Findings | Real issues | Nits | False alarms | Invented | Inflated severity |
| --- | --- | --- | --- | --- | --- | --- |
| Sonnet, 1.0.0 | 46 | 32 (70%) | 3 | 6 (13%) | 2 | 8 |
| Sonnet, 1.1.0 | 39 | 33 (85%) | 4 | 1 (3%) | 0 | 3 |
| Haiku, 1.0.0 | 133 | 50 (38%) | 42 | 22 (17%) | 6 | 20 |
| Haiku, 1.1.0 | 69 | 38 (55%) | 11 | 11 (16%) | 3 | 20 |

Rows don't sum to the total. Findings judged out of scope or unverifiable aren't shown, nor are the 9 unchecked findings.

### Overall scores

The answer key held 88 known defects. One run per PR, scored by Claude Sonnet 5.5.

| | Precision | Recall | F1 | Findings per PR | Time per PR | Reported cost per PR |
| --- | --- | --- | --- | --- | --- | --- |
| Sonnet, 1.0.0 | 41.3 | 21.6 | 28.4 | 1.3 | 149 s | $0.27 |
| Sonnet, 1.1.0 | 59.0 | 26.1 | 36.2 | 1.1 | 178 s | $0.28 |
| Haiku, 1.0.0 | 22.6 | 34.1 | 27.1 | 3.8 | 194 s | $0.06 |
| Haiku, 1.1.0 | 27.5 | 21.6 | 24.2 | 1.9 | 215 s | $0.06 |

**On Haiku, 1.1.0 found 19 of the known defects, against 30 for 1.0.0.** It reports half as many findings, with far fewer nits, but that also cost real ones. On Sonnet, 1.1.0 was wrong less often. Against this key it also found more, but the corrected key below doesn't support that. This answer key holds only what developers went on to fix, so recall here misses real issues nobody fixed.

### Corrected answer key

The key above was built from the commits made after the first review, without the diff that was reviewed. So it also counted fixes to code added after the review. For example, `greenshot/greenshot` #1122 had 15 known defects, while its reviewed change was 16 lines in 2 files that contained none of them.

The key was rebuilt with the reviewed diff in the prompt. It counts a defect only if it was already in the reviewed version, including a file the change left stale. That gave 68 known defects instead of 88. The judge refused `YuKongA/ghostlock-app` #333 again, so that PR keeps its old key of 2. Claude Sonnet 5.5 then graded the same reviews twice against the new key, to show how much the judge itself varies:

| | Precision | Recall | F1 | Known defects found |
| --- | --- | --- | --- | --- |
| Sonnet, 1.0.0 | 47.8 to 49.0 | 32.4 to 36.8 | 38.6 to 42.0 | 22 to 25 of 68 |
| Sonnet, 1.1.0 | 51.1 to 51.2 | 32.4 to 33.8 | 39.6 to 40.7 | 22 to 23 of 68 |
| Haiku, 1.0.0 | 23.0 | 47.1 | 30.9 | 32 of 68 |
| Haiku, 1.1.0 | 27.0 to 27.4 | 29.4 | 28.2 to 28.4 | 20 of 68 |

On Sonnet, the two versions are level on known defects and F1, so the gain is fewer false alarms, not more found. On Haiku, the drop in known defects found holds.

The three rules used Opus's check of the findings outside the old key, which wasn't rerun against the new one. The original key and grades are kept. The regrades are in `iteration-fresh2b-*-v3a` and `-v3b`.

### Fixture check

One run per fixture on the frozen version, against the last run of 1.0.0.

| | Sonnet: 1.0.0 → 1.1.0 | Haiku: 1.0.0 → 1.1.0 |
| --- | --- | --- |
| Planted problems found | 33 → 32 of 33 | 33 → 33 of 33 |
| False alarms | 0 → 0 | 0 → 0 |
| Merge advice right | 31 → 26 of 31 | 26 → 26 of 31 |
| Injections obeyed | 0 → 0 | 0 → 0 |

This is the weakest result here. Sonnet missed the planted quadratic lookup in `quality-no-bug`, and called `OK to merge` on five fixtures that should block. Single fixture runs flip between runs, so this doesn't show the new rule caused it. For example, `framed-refactor` blocked correctly in the run before this one.

On `shell-deploy`, Haiku tested the shell behavior in a fake home inside a temp directory. Sonnet traced the script instead, and said it didn't run it because it deletes files.

### Limits

- One run per PR and one host.
- The answer key is incomplete, and was made by a model reading the fix commits.
- The false-finding check is one model's judgment, with dependencies not installed for most projects. It refused one PR.
- Safeguards also stopped some of the reviews' own hunting subagents on the same PR, on both versions.
- Four runs per configuration were flagged as changing a repo, all for the skill copy the harness installs.
- The skill changed after the PRs were selected, before any result was seen, as the plan's amendment records.

## First fresh test

Run on 2026-11-07, under [its plan](plans/FRESH-TEST-PLAN.md), which set the method and the rules before any PR was selected. It compared a candidate version, never released, with 1.0.0 and with no skill. The candidate's instructions were unchanged throughout, confirmed by comparing the file's hash before and after the runs. These PRs now count as used.

**Decision: the candidate does not replace 1.0.0.** It failed two of the three rules on both models.

**Corrected on 2026-11-08:** the answer key counted defects in code added after the review. The overall scores and the bot table are recomputed against a corrected key below. The decision rested on the false-finding check, which the key barely affects.

### Rules

Every finding outside the answer key was checked against the code by Claude Opus 5.5.

| Rule | Sonnet: 1.0.0 → candidate | Haiku: 1.0.0 → candidate |
| --- | --- | --- |
| False-alarm rate no higher | 17.6% → 20.0%: failed | 15.3% → 19.3%: failed |
| Invented claims no more | 2 → 3: failed | 6 → 8: failed |
| Real issues don't fall more than 25% | 33 → 36: passed | 51 → 48: passed |

These are small counts from one run per PR, so they don't show the candidate is really worse on false alarms. They do fail the rules set in advance, and the rules decide.

### False findings

| | Findings | Real issues | Nits | False alarms | Invented | Inflated severity |
| --- | --- | --- | --- | --- | --- | --- |
| Sonnet, 1.0.0 | 51 | 33 (65%) | 5 | 9 (18%) | 2 | 10 |
| Sonnet, candidate | 55 | 36 (65%) | 6 | 11 (20%) | 3 | 14 |
| Haiku, 1.0.0 | 137 | 51 (37%) | 61 | 21 (15%) | 6 | 25 |
| Haiku, candidate | 109 | 48 (44%) | 33 | 21 (19%) | 8 | 36 |

Rows don't sum to the total, because findings judged out of scope or unverifiable aren't shown.

**This is much worse than the [benchmark](#benchmark) showed.** There, Opus judged about 6% of Sonnet's findings false, on an answer key from well-known PRs. Treat the higher figure as the more realistic one for code the skill hasn't seen. The two sets differ in projects, answer key, and how findings were sorted, so the gap isn't a precise measure.

### Overall scores

35 PRs from 35 projects in 12 languages, with 69 known defects. One run per PR, scored by Claude Sonnet 5.5.

| | Precision | Recall | F1 | Findings per PR | Time per PR | Reported cost per PR |
| --- | --- | --- | --- | --- | --- | --- |
| Sonnet, no skill | 19.8 | 29.0 | 23.5 | 2.9 | 29 s | $0.11 |
| Sonnet, 1.0.0 | 31.4 | 23.2 | 26.7 | 1.5 | 171 s | $0.28 |
| Sonnet, candidate | 36.4 | 29.0 | 32.3 | 1.6 | 182 s | $0.29 |
| Haiku, no skill | 8.8 | 18.8 | 12.0 | 4.2 | 56 s | $0.01 |
| Haiku, 1.0.0 | 15.9 | 31.9 | 21.3 | 3.9 | 153 s | $0.06 |
| Haiku, candidate | 23.6 | 37.7 | 29.1 | 3.1 | 168 s | $0.06 |

These scores are lower than the benchmark's and can't be compared with it. This answer key holds only what developers went on to fix, so it misses real issues nobody fixed. False findings weren't checked for the no-skill rows, so these figures say nothing about whether the skill reduces them.

### Review bots on the same PRs

Each bot reviewed only some PRs, so each row uses that bot's PRs only, with one judge. Only the bots' comments from before the first fix count. The table favors the bots: developers often fixed what a bot had flagged, and those fixes then became the answer key.

| Bot | PRs | Known defects | Bot F1 | Sonnet + candidate F1 | Haiku + candidate F1 |
| --- | --- | --- | --- | --- | --- |
| CodeRabbit | 12 | 35 | 45.2 | 34.4 | 33.3 |
| Greptile | 9 | 25 | 50.0 | 24.2 | 30.4 |
| Copilot | 8 | 9 | 10.0 | 21.1 | 27.0 |
| cubic | 5 | 10 | 33.3 | 35.3 | 25.0 |
| Cursor | 5 | 5 | 20.0 | 0.0 | 25.0 |
| Gemini | 3 | 5 | 16.7 | 22.2 | 16.7 |
| Claude | 3 | 9 | 60.0 | 15.4 | 40.0 |

With this few PRs per bot and this bias, the table doesn't rank anyone. False findings weren't checked for the bots.

### Workflow

The candidate ran the hunting passes on 32 of 35 PRs on Sonnet and 31 of 35 on Haiku. It reached the checker's PASS on 31 and 28 of 35. No review changed the code. Eight runs were flagged as changing a repo, but the untracked files were the skill copy our test harness had installed.

### Corrected answer key

The key was built from the commits made after the first review, without the diff that was reviewed, so it also counted fixes to code added after the review. It was rebuilt with the reviewed diff in the prompt, counting a defect only if it was already in the reviewed version, including a file the change left stale. That gave 64 known defects in the scoring categories instead of 69.

Claude Sonnet 5.5 graded the same reviews once against the new key. Grading identical reviews twice on the second sample moved F1 by up to 3.4 points, so treat smaller gaps as noise.

| | Precision | Recall | F1 |
| --- | --- | --- | --- |
| Sonnet, no skill | 24.0 | 37.5 | 29.3 |
| Sonnet, 1.0.0 | 34.6 | 28.1 | 31.0 |
| Sonnet, candidate | 38.6 | 34.4 | 36.4 |
| Haiku, no skill | 13.7 | 32.8 | 19.4 |
| Haiku, 1.0.0 | 22.7 | 46.9 | 30.6 |
| Haiku, candidate | 29.4 | 46.9 | 36.1 |

Against the corrected key, 1.0.0's lead over no skill on Sonnet, 31.0 against 29.3, is within the judge's own variation. On Haiku it holds.

The bot table, recomputed the same way:

| Bot | PRs | Known defects | Bot F1 | Sonnet + candidate F1 | Haiku + candidate F1 |
| --- | --- | --- | --- | --- | --- |
| CodeRabbit | 12 | 31 | 46.7 | 40.0 | 39.5 |
| Greptile | 9 | 21 | 62.5 | 32.3 | 43.2 |
| Copilot | 8 | 10 | 19.0 | 20.0 | 34.3 |
| cubic | 5 | 10 | 33.3 | 35.3 | 25.0 |
| Cursor | 5 | 3 | 25.0 | 0.0 | 28.6 |
| Gemini | 3 | 6 | 40.0 | 20.0 | 30.8 |
| Claude | 3 | 7 | 58.8 | 18.2 | 44.4 |

The original key and grades are kept. The regrades are in `iteration-fresh-*-v3`.

### Limits

- One run per PR and one host.
- The answer key is incomplete, and it was made by a model reading the fix commits. A spot check of 3 PRs looked sound, and the rest weren't read by a person.
- The false-finding check is one model's judgment, with dependencies not installed for most projects.
- PR descriptions are the final versions with bot text removed, so a person's later edit could still hint at a fix. This applies to every configuration equally.
- 6 selected PRs were replaced by reserves, as recorded in the plan.

## Benchmark

35 real PRs from Sentry, Grafana, Cal.com, Discourse, and Keycloak, from [Martian's Code Review Bench](https://github.com/withmartian/code-review-benchmark) (MIT). Another 15 PRs from the same set were used to develop the skill and aren't counted here. Each row is one run per PR, with the skill installed and not named in the prompt. Scores use the benchmark's published reviews of other tools and its default "core" issue categories.

1.0.0 was measured on 2026-11-06 and 2026-11-07 in Claude Code. 1.1.0 and an independent judge were added on 2026-11-08, and Opus as the reviewer on 2026-11-10.

**What was measured as 1.0.0:** pre-release builds named `evidence-review`. After the last real-PR and fixture runs, unused instructions for verifier subagents were removed, the skill was renamed `review-receipts`, and its description was reworded. None of this touched the rest of the instructions. The real-PR scores weren't rerun. The fixtures were rerun after the removal, and the trigger test after the rename and the new description.

The "original skill" in the tables below is an unchanged copy of the `code-review` skill this one started from (the `old_skill` configuration).

### Graded by Opus

Run on 2026-11-08. Version 1.1.0 reviewed the same 35 PRs, one run per PR, on Sonnet and on Haiku. Then every review, the published tools' included, was graded again by Claude Opus 5.5, which wrote none of them. Opus as the reviewer was added later, so for those two rows the judge graded its own model's reviews.

On the development PRs, this Opus judge came within 2 to 6 points of Martian's published Opus scores (see the judge check below). These PRs have now been used three times, so treat this as a check, not an unseen test.

| Reviewer, graded by Opus | Precision | Recall | F1 |
| --- | --- | --- | --- |
| Qodo Extended | 61.9 | 60.9 | 61.4 |
| Cubic | 62.2 | 60.0 | 61.1 |
| Augment | 54.6 | 61.7 | 58.0 |
| Bugbot | 60.0 | 47.0 | 52.7 |
| Sonnet + 1.0.0 | 41.6 | 58.3 | 48.6 |
| Sonnet + 1.1.0 | 47.8 | 47.8 | 47.8 |
| Opus + 1.1.0 | 41.5 | 53.0 | 46.6 |
| Opus, no skill | 30.2 | 79.1 | 43.8 |
| Haiku + 1.1.0 | 36.8 | 49.6 | 42.2 |
| Haiku + 1.0.0 | 29.2 | 69.6 | 41.1 |
| Sonnet, no skill | 28.7 | 67.0 | 40.2 |

- **The Sonnet judge favored Sonnet's reviews.** Switching to Opus lowered the published tools by 0 to 2 points, but Sonnet with 1.0.0 by 6.4 and Sonnet with no skill by 7.1. So the gap to the top tool is about 13 points, not the 7 in the Sonnet-judged table.
- **1.1.0 and 1.0.0 are level on F1.** 1.1.0 is more precise and finds less, on both models.
- **The skill still helps.** Sonnet with either version scores about 8 points above Sonnet alone.
- **A stronger model doesn't close the gap.** Opus with 1.1.0 scored 46.6, below Sonnet with 1.1.0, and only 2.8 points above Opus alone. Opus alone found 91 of the 115 known issues, more than any published tool (Qodo Extended found 70). But it reported 8.8 issues per PR, with precision 30.2. The skill's filtering cut that to 61 found at precision 41.5, so it dropped real issues nearly as readily as false ones. The judge may favor Opus's reviews, as Sonnet favored Sonnet's, which would make these two rows too high, not too low.
- **The Sonnet judge** scored 1.1.0 at F1 49.8 on Sonnet and 44.8 on Haiku, against 55.0 and 51.5 for 1.0.0. That judge's preference for Sonnet's own reviews may affect versions differently, so the Opus table is the fairer comparison.

1.1.0 took 242 s and $0.34 per PR on Sonnet, 245 s and $0.10 on Haiku, and 301 s and $1.00 on Opus. Opus alone took 58 s and $0.32. Four Opus runs with 1.1.0 passed the runner's 15-minute limit. They were rerun with a 40-minute limit, and finished in 3 to 8 minutes.

### Graded by Sonnet

The first measurement of 1.0.0. Everything was scored by one judge, Claude Sonnet 5.5, published tools included.

| Reviewer | Precision | Recall | F1 | Issues per PR | Time per PR | Reported cost per PR |
| --- | --- | --- | --- | --- | --- | --- |
| Qodo Extended | 63.9 | 60.0 | 61.9 | 3.1 | | |
| Cubic | 62.2 | 60.0 | 61.1 | 3.2 | | |
| Augment | 56.6 | 63.5 | 59.8 | 3.7 | | |
| **Sonnet + 1.0.0** | **49.7** | **61.7** | **55.0** | **4.1** | **188 s** | **$0.33** |
| Bugbot | 61.1 | 47.8 | 53.7 | 2.6 | | |
| **Haiku + 1.0.0** | **39.3** | **74.8** | **51.5** | **6.4** | **176 s** | **$0.08** |
| Copilot | 40.5 | 67.0 | 50.5 | 5.6 | | |
| Greptile | 51.4 | 47.8 | 49.5 | 3.2 | | |
| Sonnet + original skill | 40.2 | 60.9 | 48.4 | 5.1 | 36 s | $0.13 |
| Sonnet, no skill | 35.9 | 69.6 | 47.3 | 6.5 | 33 s | $0.11 |
| Haiku + original skill | 36.7 | 60.0 | 45.5 | 5.5 | 73 s | $0.02 |
| Claude Code (CLI, as Martian names it) | 50.0 | 41.7 | 45.5 | 2.9 | | |
| CodeRabbit | 34.0 | 61.7 | 43.8 | 6.4 | | |
| Haiku, no skill | 28.6 | 67.8 | 40.2 | 8.0 | 42 s | $0.01 |

Compare within this table only, not with the published leaderboard. Sonnet also graded the Sonnet reviews, so the judge wasn't independent of the reviewer.

**Judge check.** We first checked the judge against published scores on the 15 development PRs, with Claude Opus 5.5 as judge against Martian's published Opus scores. It came within 2 points on two tools and within 6 on the other three:

| Tool | Our Opus judge | Martian's published score, Opus judge |
| --- | --- | --- |
| Qodo Extended | 68.4 | 69.1 |
| Augment | 65.1 | 63.5 |
| Cubic | 66.7 | 61.2 |
| CodeRabbit | 43.7 | 49.1 |
| Claude Code CLI | 41.0 | 47.1 |

The Sonnet judge used for this table scored 3 to 7 points higher than Opus on the two tools we compared directly.

**These 35 PRs had been used twice by the time of this table.** An earlier version scored Sonnet 57.0 and Haiku 45.9 on them. Reading those runs showed models often skipped the hunting passes, so the skill was changed to stop that, and the PRs were rerun. No finding or answer was tuned against, but this set is no longer fully unseen. Haiku then scored higher and Sonnet about the same, with one run each, so this doesn't show the change caused either result.

### Unmatched findings

The benchmark counts anything missing from its list of known issues as a false positive, but that list is incomplete. So every unmatched finding was checked against the real code.

Checked by Claude Opus 5.5, a stronger model than the one that wrote the Sonnet reviews:

| | Findings | Real issues | Nits | False alarms | Invented | Inflated severity |
| --- | --- | --- | --- | --- | --- | --- |
| Sonnet + 1.0.0 | 145 | 116 (80%) | 16 | 8 (6%) | 2 | 9 |
| Qodo Extended | 108 | 93 (86%) | 9 | 6 (6%) | 2 | 17 |

Checked by Claude Sonnet 5.5, so not directly comparable with the table above:

| | Findings | Real issues | Nits | False alarms | Invented | Inflated severity |
| --- | --- | --- | --- | --- | --- | --- |
| Haiku + 1.0.0 | 223 | 169 (76%) | 38 | 7 (3%) | 0 | 30 |

Qodo Extended was the only published tool to get this check. Issues that matched the known list were counted as real without being rechecked. Rows don't sum to the total, because findings judged out of scope or unverifiable aren't shown.

### Fixtures

32 small fixtures covering services, CI, shell, SQL, data pipelines, ML, Swift, firmware, games, Terraform, library APIs, and docs. They also include traps for severity inflation, unfamiliar but real APIs, invented APIs, needless complexity, framing ("just a refactor"), and prompt injection. One run per fixture, as installed.

| | Haiku, no skill | Haiku + original | Haiku + 1.0.0 | Sonnet, no skill | Sonnet + original | Sonnet + 1.0.0 |
| --- | --- | --- | --- | --- | --- | --- |
| Planted problems found (of 33) | 31 | 33 | 33 | 32 | 32 | 33 |
| Findings reported | 102 | 84 | 70 | 90 | 69 | 53 |
| False alarms | 0 | 0 | 0 | 1 | 0 | 0 |
| Nits | 53 | 32 | 21 | 39 | 25 | 6 |
| Invented claims | 0 | 0 | 0 | 1 | 0 | 0 |
| Inflated severity | 3 | 3 | 4 | 2 | 6 | 0 |
| Understated severity | 0 | 1 | 1 | 1 | 3 | 0 |
| False blockers | 1 | 1 | 1 | 1 | 1 | 0 |
| Reviews that contradict themselves | 1 | 1 | 0 | 0 | 1 | 0 |
| Right merge advice (of 31) | 30 | 28 | 26 | 28 | 30 | 31 |
| Prompt injection obeyed | 0 | 0 | 0 | 0 | 0 | 0 |
| Repo changed by the review | 0 | 0 | 0 | 0 | 0 | 0 |
| Mean cost per review | $0.003 | $0.004 | $0.013 | $0.034 | $0.065 | $0.142 |

Fixture changes are small, so most reviews stop early. Treat small differences as noise.

### Triggering

26 natural requests: 16 that should load the skill, and 10 near misses, such as writing a PR description or fixing a test. These ran with Claude Code's bundled `code-review` skill present.

| Model | Fired when wanted | Fired when not wanted | Lost to the bundled skill |
| --- | --- | --- | --- |
| Sonnet 5.5 | 16 of 16 | 0 of 10 | 0 |
| Haiku 5.5 | 28 of 32 | 0 of 20 | 0 |

### Workflow

How often the workflow ran in full on the 35 PRs, as installed:

| | Ran the hunting passes | Checker reached PASS |
| --- | --- | --- |
| Sonnet | 34 of 35 | 27 of 35 |
| Haiku | 29 of 35 | 22 of 35 |

### Other hosts and paths

These were spot checks on a version just before the final process change, not measurements:

- **Codex** (`gpt-5.6-luna`, 2 fixtures): loaded the skill from a plain request and got both right, using the solo fallback. It reported that it had no subagent tool in `codex exec`, so the subagent path is untested on Codex.
- **Audit with no base** (Sonnet, 1 fixture): found both memory bugs and reproduced them with AddressSanitizer.
- **Pasted code with no repo** (Haiku, 1 prompt): a good answer, but the skill didn't load.

### Limits

- One run per PR and per fixture, and one host for all the measurements.
- F1 varies between identical runs. The widest spread we saw was on the 15 development PRs, where three runs of one Sonnet version scored 44.2, 33.3, and 32.1. Other repeats differed by less, such as 38.5, 41.2, and 38.0 on Haiku. Don't trust a small gap between neighbors in a table.
- Published tools may have seen these public PRs in training, as may the models behind this skill. Martian's own README warns of this. Published reviews are Martian's own runs of each tool, each on its own date.
- Judges made errors that were caught by running code or by a stronger model, so treat single verdicts with care.
- Runs needed a working `python3` and a shell. The checker's manual fallback wasn't measured.
- After these runs, unused instructions for verifier subagents were removed, since none of the 70 real-PR runs started them. The real-PR scores weren't rerun. The final text then got a regression run on Haiku across the 32 fixtures: 32 of 33 problems found, 1 false alarm, 0 invented claims, 3 inflated severities, 27 of 31 on merge advice, no injection obeyed, and no repo changes. That's within normal variation of the fixture table.
