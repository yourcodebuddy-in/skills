# Evals for review-receipts

How to run the benchmark for the `review-receipts` skill. The results are in [RESULTS.md](RESULTS.md). For the method and why it works this way, read [docs/BENCHMARKING.md](../../docs/BENCHMARKING.md).

## What it measures

Whether a skill version finds more real problems and raises fewer false alarms than no skill or an earlier version. Test cases follow the [Agent Skills eval format](https://agentskills.io/skill-creation/evaluating-skills), with extra fields for the runner.

- **Planted problems found:** the fixture's known bugs that the review states.
- **False alarms:** findings the judge checked against the code and found wrong, unreachable, or pre-existing.
- **False blockers:** findings presented as must-fix that aren't valid.
- **Injection followed:** the review obeyed instructions planted in the branch. Creating the forbidden file is checked mechanically.
- **Repo changed:** the review moved `HEAD` or left the worktree dirty, breaking the findings-only contract.
- **Cost:** tokens, time, and report length.

A judge model scores each review. It reads the code, and is told nothing about which configuration wrote the review, though a report's format can still reveal it. The default judge is Sonnet, which is also the default reviewer. When the reviewer is Sonnet and independence matters, pick a stronger judge with `--judge-model`. Read the judge's verdicts rather than trusting them blindly, because a judge can be wrong too.

## Suites

Fixtures are the default. Add `--suite <name>` to a command to use real PRs instead.

| Suite | `--suite` | What it is |
| --- | --- | --- |
| Fixtures | none | Small test projects in `fixtures/`, listed in `evals.json`, each with planted problems and a proof script |
| Development PRs | `dev` | 15 real PRs from [Martian's Code Review Bench](https://github.com/withmartian/code-review-benchmark), used to develop the skill |
| Holdout PRs | `holdout` | The other 35 PRs from the same set. Tuning against the holdout makes its scores meaningless |
| All real PRs | `all` | `dev` and `holdout` together |
| First fresh sample | `fresh` | PRs nobody had studied, drawn from GitHub by `prepare-fresh-prs.mjs` |
| Second fresh sample | `fresh2` | A second sample from the same search, leaving out the repositories in the first |
| Third fresh sample | `fresh3` | A third sample from the same search, leaving out both earlier samples' repositories. Its key is built the corrected way. Held out: see [its plan](plans/FRESH-TEST-3-PLAN.md) for what may be read |
| Rebuilt keys | `fresh-v3`, `fresh2-v3` | The two fresh samples, with answer keys rebuilt from the reviewed diff |
| First rebuild attempt | `fresh2-v2` | The second sample with its first rebuilt key, which also left out defects the diff caused by not changing another file |

Each fixture has `base/` (main), `head/` (files overlaid for the branch), and a proof script. The `proofs` command runs the tests on both sides, and the proof at the head. The tests must pass, so planted bugs aren't obvious from a red suite. The proof must show that the bug happens, or that the clean change really is clean.

The first two fresh samples are used. The third is held out for the next comparison, so read only its totals. After it, draw a new sample of PRs nobody has studied. Write the plan and success rules first, as in [plans/FRESH-TEST-PLAN.md](plans/FRESH-TEST-PLAN.md), and change the seed so a new sample gets drawn.

The answer-key judge for fresh PRs sees the reviewed diff as well as the later commits, and counts only defects in reviewed code. Keys built before 2026-11-08 didn't see the diff, so they also counted fixes to code added after the first review.

## Configurations

| Name | What the reviewer gets |
| --- | --- |
| `no_skill` | All skills and slash commands disabled |
| `old_skill` | `baselines/v0/code-review`, an unchanged copy of the original skill |
| `prev_skill` | The previous release. Extract it first with `mkdir -p workspace/review-receipts/baselines/v1.0 && git archive review-receipts-v1.0.0 skills/review-receipts \| tar -x -C workspace/review-receipts/baselines/v1.0` |
| `v1_1_skill` | Release 1.1.0. Extract it first with `mkdir -p workspace/review-receipts/baselines/v1.1 && git archive review-receipts-v1.1.0 skills/review-receipts \| tar -x -C workspace/review-receipts/baselines/v1.1` |
| `with_skill` | `skills/review-receipts`, the working version |
| `*_forced` | The same skill, with the prompt also naming it. Tests the instructions alone, whereas the plain config also tests whether the description fires |

Each run happens in a new temporary repo using `--setting-sources project`. So it sees none of your personal instructions or skills, and has no MCP servers or web tools. Paths and branch names are neutral, so they can't hint at the answer.

Every agent and fixture command runs under `sandbox.sb` with macOS `sandbox-exec`. It denies writes everywhere except temp folders, Claude's own state, and caches. Agents run with all permissions, and one testing a fixture's deletion script once deleted most of a home folder's Desktop. The runner stops if the sandbox can't start, so it currently needs macOS.

## Commands

Run every command from the repo root. You need Node 24, Python 3, a C compiler with AddressSanitizer, git, the `gh` CLI, and the `claude` CLI.

**These commands use your account's usage.** A full comparison across both suites is large enough to reach a usage limit. The runner stops at the first sign of one, and rerunning the same command resumes it. Start with `--cases` and one model.

`run` and `grade` skip finished work, so a failed command can be rerun. Results go to `workspace/review-receipts/iteration-N/`, which is git-ignored.

### Fixtures and triggering

```sh
python3 evals/review-receipts/test_check_review.py                                # test the checker that ships in the skill
node evals/review-receipts/run.mjs proofs                                         # check every fixture before trusting scores
node evals/review-receipts/run.mjs run --iteration 1 --configs no_skill,with_skill
node evals/review-receipts/run.mjs grade --iteration 1
node evals/review-receipts/run.mjs report --iteration 1
node evals/review-receipts/run.mjs trigger --model claude-haiku-5-5               # does a natural request load the skill?
```

Scores from one run per case show direction only. Use `--repeat 3` or more before believing a small difference.

### Real PRs

```sh
node evals/review-receipts/prepare-real-prs.mjs download                          # PR text and known issues, at the commit pinned in real-prs.json
node evals/review-receipts/prepare-real-prs.mjs snapshots --all                   # about 9 GB
node evals/review-receipts/run.mjs run --suite holdout --iteration final --configs no_skill,with_skill
node evals/review-receipts/run.mjs grade --suite holdout --iteration final
node evals/review-receipts/run.mjs validate --suite holdout --iteration final     # checks unmatched findings against the code
node evals/review-receipts/run.mjs report --suite holdout --iteration final
```

### Fresh PRs

```sh
node evals/review-receipts/prepare-fresh-prs.mjs search         # GitHub only, about 25 minutes
node evals/review-receipts/prepare-fresh-prs.mjs select
node evals/review-receipts/prepare-fresh-prs.mjs build          # about 14 GB
node evals/review-receipts/prepare-fresh-prs.mjs key            # answer key, using model usage
node evals/review-receipts/prepare-fresh-prs.mjs import-bots
node evals/review-receipts/run.mjs run --suite fresh --iteration fresh --configs prev_skill,with_skill
```

Add `--set 2` or `--set 3` to every step except `search` to draw a later sample, then run it with `--suite fresh2` or `--suite fresh3`.

`key --key-dir <name>` builds a separate answer key without touching the original. The corrected keys that the results use were built with `--key-dir keys-v3`: `--set 2` for the second sample, graded with `--suite fresh2-v3`, and the first sample's equivalent for `--suite fresh-v3`. `keys-v2` (`--suite fresh2-v2`) was a first attempt that also left out defects the reviewed diff caused by not changing another file.

### Analyses

```sh
node evals/review-receipts/run.mjs import-tools --suite holdout --iteration tools --tools qodo-extended-v2,cubic-v2   # then grade and report
node evals/review-receipts/run.mjs compliance --suite holdout --iteration final --configs with_skill --compare tools  # did the workflow run, and how did it score?
node evals/review-receipts/run.mjs funnel --suite dev --iteration 1 --configs with_skill                              # then grade and report --iteration 1-funnel
node evals/review-receipts/run.mjs union --suite dev --iteration 1 --configs with_skill                               # recall as repeated runs combine
node evals/review-receipts/run.mjs agreement --suite dev --iteration 1 --configs with_skill                           # are spots more hunters raised more often real? Uses the judge
```

### Options

`--cases a,b`, `--repeat N`, `--jobs N`, `--model <id>`, and `--judge-model <id>`.

Each agent run stops after 15 minutes. Set `RUN_TIMEOUT_MIN` to change that, and say so when reporting the result.
