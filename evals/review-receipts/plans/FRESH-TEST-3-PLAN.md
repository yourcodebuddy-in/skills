# Third fresh test plan

Written on 2026-11-30, before any PR in this sample was selected or any result was seen. Both earlier fresh samples are used, so no claim about a new version can be tested until there's a new one.

## Purpose

This sample has two jobs:

1. **A baseline now.** Measure 1.1.2 and the same model with no skill on pull requests neither was developed against. Every published number for review-receipts so far was measured on 1.1.0 or 1.0.0.
2. **A holdout for the next change.** A later version is compared with 1.1.2 on these PRs, under rules written before that comparison is run.

The second job only works if nothing about this sample shapes the next version. So until a later version is compared on it:

- Only the totals in the [record](#record) are read: recall, false-alarm rate, invented claims, real issues, cost and time, per configuration and model.
- No review, answer-key entry, judge verdict or per-PR result is opened. That includes reading them to find out why a defect was missed. Diagnosis uses the spent samples (`dev`, `holdout`, `fresh`, `fresh2`) instead.
- Any exception is recorded here, with the PR and what was read.

## The pull requests

The same rules and procedure as [the first fresh test](FRESH-TEST-PLAN.md), drawn from the candidates its search found on 2026-11-07, with these differences:

- The seed is `fresh-3-2026-11-30`.
- No repository from the first or second sample is used, including their reserves.
- The answer key is built the way the corrected keys were (`keys-v3`): the judge sees the reviewed diff and the later commits, and counts only defects in the reviewed code.

Blocks of bot-written text get removed from PR descriptions before any run, and any new kind found gets recorded.

## What gets run

One run per PR, on Sonnet and on Haiku, for:

- `with_skill`: review-receipts 1.1.2, frozen at the `SKILL.md` hash recorded below.
- `no_skill`: the same model and host with no skill.

A judge (Claude Sonnet 5.5) matches each report to the answer key. A judge (Claude Opus 5.5) checks every finding not in the key against the code, for both configurations on both models. Published bots' comments on these PRs, from before the first fix, are scored with the same matching judge.

## What it reports

No version decision rides on this baseline. It reports, per configuration and model:

- **Known defects found:** findings matching the answer key, out of all key defects.
- **False-alarm rate:** findings judged wrong, divided by all findings.
- **Invented claims:** findings that state something about the code that isn't there.
- **Real issues:** matches plus unmatched findings judged valid.
- **Benchmark F1,** cost and time per PR.

## Rules for the later comparison

Written now, so they can't be fitted to a result. A later version replaces 1.1.2 only if, on both models, against 1.1.2 rerun on the same day and host:

1. Its false-alarm rate is no higher.
2. Its invented claims are no more.
3. Its known defects found rise by at least 5 of the key's defects on Sonnet, and don't fall on Haiku.

Rule 3 is set at 5 defects because one run per PR moves the count by a few defects run to run. A smaller gain can't be told apart from noise with one run each. A change aimed at something other than recall needs its own rules, written into a new section here before it's run.

## Rules while running

- No change to the skill between selecting PRs and finishing the runs.
- The answer key isn't read, as above.
- All totals get published, whichever way they go.

## Record

- **Selection:** `select --set 3` qualified 377 of 1,396 candidates. 251 were left out for a repository in an earlier sample.
- **PRs that couldn't be built, and were replaced by reserves:** `tenstorrent/tt-metal` #57047 (repo over about 2 GB).
- **Sample:** 35 PRs in 12 languages, 28 with later commits and 7 without, with 74 known defects from the answer key. 9 PRs have none, 2 of them among the 28. By language: 4 each for JavaScript, TypeScript, Java, C# and Ruby, 3 each for PHP and Go, 2 each for C++, Kotlin, Swift and Rust, and 1 for Python.
- **New kind of bot-written text, removed before any run:** Kodus's `kody-pr-summary` block, on `Belphemur/SoundSwitch` #2452. `prepare-fresh-prs.mjs` now strips it.
- **Text left in PR descriptions:** contributor-template comments on 4 PRs, and a non-bot marker on `pascalorg/editor` #939.
- **Fixed while building the key:** `meshtastic/Meshtastic-Android` #7806 has a top-level path named `feature`, the snapshot's branch name, so `git diff main feature` failed. It now ends with `--`. No key entry was read.
- **Frozen version:** `SKILL.md` hash `2aac0240f68b5a50`, the 1.1.2 release.
- **Key cost:** $5.18 reported by the judge.
- **Fixed while scoring:** one judge reply without structured output stopped a whole scoring batch. `run.mjs grade` now logs such a run and goes on, and a rerun scored it. All 179 runs, bots included, were scored, and all 140 model runs had their findings outside the key checked.
- **Totals read:** those in [the results](../RESULTS.md#third-fresh-test), and the changed-file list in each run's `timing.json`, to check a flag on 8 runs. That list held only the skill folder the runner installs.
- **Cost:** $49.74 in all.

## Comparison rules for review-receipts 2.1.1 (agy)

Written on 2027-01-02, before building local `fresh3` snapshots/keys or running any `2.1.1` review on `fresh3`.

- **Frozen versions:**
  - `with_skill` (`review-receipts 2.1.1`): `skills/review-receipts/SKILL.md` SHA-256 `8aa3058167e1e57c867a615cc4e5dd4cb5c4244d527e8d5d378542e5206db9ba` (commit `e9dd7e5`).
  - `v2_0_1_skill` (`review-receipts 2.0.1`): extracted from commit `b513789`.
  - `no_skill`: clean-room agent with user-global skills/`AGENTS.md` blocked by `sandbox-agy.sb`.
- **Host & models:** `agy` inside `evals/review-receipts/sandbox-agy.sb`, worker `gemini-4-neon-medium` (`repeat=1` per PR across all 35 PRs × 3 configs = 105 runs), blind matching judge and code-validation judge `gemini-4-neon-high` (`--judge-host agy --judge-model gemini-4-neon-high --blind true`). Because the original `fresh3` answer key was not stored in git, `prepare-fresh-prs.mjs key --set 3 --host agy --model gemini-4-neon-high` rebuilds the `keys-v3` answer key locally without reading any key entries.
- **Pass bars (3-way comparison on the 35 `fresh3` PRs):**
  1. **False-alarm & fabrication ceiling:** `2.1.1`'s code-validated false-alarm rate is `<= 5%` and no higher than `2.0.1` or `no_skill`, and invented/fabricated claims are no higher than `2.0.1` (`<= 2` across 35 PRs).
  2. **Signal-to-noise vs. `no_skill`:** `2.1.1` beats `no_skill` on benchmark `F1` by at least `+3.0` points, achieves a higher real-issue share (`(key matches + valid unmatched) / total findings`), and cuts nits + out-of-scope noise by at least `50%`.
  3. **Parity or gain vs. `2.0.1`:** `2.1.1` matches or beats `2.0.1` on benchmark `F1` (allowing `-1.5` points for single-run variance) and real-issue share, with `>= 95%` `skill_fired` and `0` repo edits.
- **Constraints:** No review, answer-key entry, or per-PR verdict of `fresh3` is read until all 105 runs, grading, and validation finish. All totals are published whichever way they go, with the same-family Neon judge caveat stated plainly.

### Record (`2.1.1` `agy` run, 2027-01-02)

- **Snapshots & key:** `35 PRs built, 1 replaced` (`tenstorrent-tt-metal-57047`, 2475 MB); key rebuilt locally via `prepare-fresh-prs.mjs key --set 3 --host agy --model gemini-4-neon-high` (`64` defects across 35 PRs, 10 with 0 defects, 0 failed; zero key entries read).
- **Runs & validation:** `105/105` reviews completed (`1` timeout on `2.1.1`), `105/105` blind gradings, and `100%` of unmatched findings code-validated (`135/135` `no_skill`, `56/56` `v2.0.1`, `52/52` `2.1.1` after one retry pass on 7 empty-output validations).
- **`timing.json` flag check (only fields read outside totals):** `no_skill`'s 5 `skill_fired` hits were upstream repo-local skills (`review-pr`, `mautic-dev`, `odl-review`, `review-architecture`, `local-review`), with `review-receipts` firing `0/35` on `no_skill` and `35/35` on `v2.0.1`/`2.1.1`. `v2.0.1` and `2.1.1`'s 3 `dirty_files` flags held only the runner-installed `.agents/` or `.claude/` skill folder (`0` actual repo edits); `no_skill` wrote `gh-pr-review.md` in 1 repo.
- **Outcome:** `2.1.1` passed all `3/3` bars (`F1 40.0` vs `30.6` `no_skill` / `41.1` `2.0.1`; `97.5%` real issues vs `69.0%` / `94.3%`; `0.0%` FA vs `2.9%` / `1.1%`; `0` nits vs `44` / `3`; `1` inflated sev vs `7` / `5`; `80.8K` tok vs `78.6K` / `76.2K`). Sample is now spent.
