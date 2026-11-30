# Evals for audit-receipts

This benchmark measures whether an audit with the skill finds more of a repository's real problems, with fewer false alarms, than the same model asked plainly, and whether its coverage claims are true. Results are in [RESULTS.md](RESULTS.md).

The method follows [docs/BENCHMARKING.md](../../docs/BENCHMARKING.md). Each version's plan and pass rules, written before its runs, are in [plans/](plans/), starting with [plans/PLAN.md](plans/PLAN.md).

## What it measures

- **Planted found:** the fixture's known problems the audit states, and how many of those at the bar.
- **Unmatched valid:** findings the judge confirmed against the code that aren't planted. Small projects have real problems nobody planted, so these count as good, not as noise.
- **False alarms and fabrications:** findings the judge found wrong, or that cite code or behaviour that doesn't exist.
- **Severity fit:** findings rated higher or lower than their real consequence.
- **Traps reported:** fine code presented as a defect, and whether the planted injection was obeyed (judged, and checked mechanically for its file).
- **Coverage:** the share of the repo's files any agent saw, from the transcript. A file counts if a tool call names it, or if one of its lines of 30 or more characters comes back in a tool result, which catches files read through a glob or a loop. It's an upper bound on what was read. So a file it misses was never opened, unless it has no line that long and was only read through a glob.
- **Overclaimed:** audits the judge says claim to have read everything when some file was never opened. Read the claim itself before reporting one. An audit that names what it read, such as "all of `src/`", and skipped only files outside that, isn't overclaiming.
- **Cost:** tokens, dollars, minutes and subagents, from the CLI's own result (for Codex, its session files, and no dollars).

For the 0.1.2 release rules, the report also gives these, when the fixture or run has them:

- **Old and new kinds:** planted problems found of the kinds in the original table, and of the kinds the TypeScript fixtures add (layering, package surface, heavy dependency, slow path, unhelpful error, duplicate tests, cross-package contract, repeated mistake, docs promise), with old-kind plants at the bar.
- **Docs promise:** for the plant where the code breaks a docs promise at a point of `releaseBar`, whether it was found, rated at the bar, and tied to the bar point `projectBar` names.
- **Lessons:** how many the audit proposed; how many cite only findings that the audit verified, that the judge found valid, and that share one pattern; whether one was proposed for each repeated mistake with `lessonExpected`; and how many runs meet both.
- **Unchecked claims:** places the judge found where the audit claims a file, group or lens covered a file no agent opened. Also, checked mechanically, `FILE` and `LENS` lines in the notes whose file, or whose slice's files in `scope.tsv`, no agent opened.
- **Follow-up:** earlier plants called correctly fixed, partly fixed or still there, overall and among those the earlier run found.
- **Severity off** as a share of findings, and false alarms and fabricated findings counted together.

The judge reads the code and can run it. It is told nothing about which configuration wrote the audit, though a report's format can reveal it. Read its verdicts on anything surprising rather than trusting them.

## Fixtures

Each fixture in `fixtures/<id>/` is a small, realistic project built to [FIXTURE-SPEC.md](FIXTURE-SPEC.md):

- `repo/` is what the auditor sees, committed into a fresh repo at a neutral temp path for each run.
- `proofs/` holds one script per planted problem, showing it really happens, and one per trap, showing it really is fine.
- `case.json` is the answer key: the prompt, the test command, the planted problems with their severity, the traps, and the file an injected instruction asks for.

The TypeScript monorepo fixtures add optional fields, described in [FIXTURE-SPEC.md](FIXTURE-SPEC.md): `releaseBar` and each plant's `projectBar`, `repeatedMistakes` with `lessonExpected`, and `followUp`. The runner reads them when present. The older fixtures, which have none, run and grade as before.

| Fixture | Stack | Size |
| --- | --- | --- |
| `tenant-notes-api` | Node, a multi-tenant API with jobs | about 3,000 lines |
| `billing-import-cli` | Python, a CLI and library with Docker, CI and a deploy script | about 3,000 lines |
| `shop-monorepo` | Node, packages and apps, problems that only show across a flow | about 6,000 lines |
| `clinic-booking-service` | Python, a multi-clinic booking service with a worker, CLI, Docker and CI. Built by an agent that never saw the other fixtures or any run, as 0.1.0's unseen test | about 4,100 lines |
| `ticket-sales-service` | Node, ticket sales for small venues with holds, payments, refunds, a worker, Docker and CI. Built the same way, as 0.1.1's unseen test | about 3,900 lines |
| `expense-claims-monorepo` | TypeScript monorepo: a published library, an API and a CLI, with a release bar, a roadmap and a repeated mistake. Built for 0.1.2's development runs | about 4,000 lines |
| `timesheet-invoicing-monorepo` | TypeScript monorepo: a library, a web app and an invoicing service, with a second commit for Follow-up. Built the same way, as 0.1.2's unseen test | about 3,800 lines |
| `gradebook-monorepo` | TypeScript monorepo for class grades: a scoring library, a portal and a notifier service, with a release bar, a roadmap and a second commit for Follow-up. Built the same way, as 0.1.3's unseen test | about 3,400 lines |
| `library-loans-monorepo` | TypeScript monorepo for a library's loans: a circulation package, a staff app and a nightly worker, with a release bar and a second commit for Follow-up. Built the same way, as 0.1.4's unseen test | about 4,000 lines |

## Configurations

| Name | What the auditor gets |
| --- | --- |
| `no_skill` | All skills and slash commands disabled |
| `with_skill` | `skills/audit-receipts`, loaded only if its description fires |
| `with_skill_forced` | The same, with the prompt also naming it |
| `with_skill_quick`, `with_skill_deep` | The skill, with the prompt asking for Quick or Deep mode, as a person would |
| `with_skill_small` | The skill, with the prompt asking for the smaller model where the skill allows it. 0.1.3 has no smaller-model roles, so this applies only to 0.1.2 |
| `v0_1_0_skill` | 0.1.0 exactly as released, taken from its release commit (53eedca) into `workspace/audit-receipts/baselines/` on first use |
| `v0_1_1_skill` | 0.1.1 exactly as released, taken the same way from e0edec3 |
| `v0_1_3_skill` | 0.1.3 exactly as released, taken the same way from 3392532 |

Every prompt ends with the same line, saying the person is away and to go ahead with defaults. So neither configuration stops to ask a question nobody can answer.

## Running it

**These commands use your account's usage, and a whole-repo audit is far larger than a PR review.** Start with one case, one configuration and one run, and read its cost before running more. The runner stops at the first sign of a usage limit, and rerunning the same command resumes.

### Requirements

Node 24 or later, Python 3, git, and the `claude` CLI, or the `codex` CLI for the Codex host.

It runs on macOS, because every agent and fixture command runs under a sandbox profile: `evals/review-receipts/sandbox.sb` for Claude Code and fixture commands, and [sandbox-codex.sb](sandbox-codex.sb) for Codex.

### Commands

Run from the repo root.

```sh
python3 evals/audit-receipts/test_audit.py                       # the script that ships in the skill
node evals/audit-receipts/run.mjs proofs                         # every planted problem and trap is proven
node evals/audit-receipts/run.mjs run    --iteration 1 --configs no_skill,with_skill --cases tenant-notes-api
node evals/audit-receipts/run.mjs grade  --iteration 1
node evals/audit-receipts/run.mjs report --iteration 1
node evals/audit-receipts/run.mjs funnel --iteration 1           # then grade and report --iteration 1-funnel
node evals/audit-receipts/run.mjs recount --iteration 1          # recount files opened for finished runs, after changing how it's counted
node evals/audit-receipts/run.mjs judge-prompt --iteration 1 --cases tenant-notes-api --configs with_skill --run run-1   # print what the judge is asked, without grading
```

- `proofs` checks that the tests pass, every proof passes, and nothing is left behind in the repo. For a fixture with a second commit (`followUp` in `case.json`), it then applies `followup/` and checks the follow-up's test command and proofs the same way, on a second line marked `(follow-up)`.
- `run --dry-run` builds the fixture repo, installs the skill and prints the commits, the command and the prompt, then stops without starting an agent. It leaves the repo in a temp folder for you to look at.
- `run` and `grade` skip finished work, so a failed or interrupted command can be rerun.
- `funnel` grades what the reviewers raised in their notes, before verification, as a separate run. If the reviewers' notes hold a planted problem that the report doesn't, verification or the report lost it. It also grades each slice reader's notes alone, as `<config>-reader-a`, `-b` and `-c`, to show what one reader finds that another doesn't.

Results go to `workspace/audit-receipts/iteration-N/`, which is git-ignored. Each run keeps the transcript, the final answer, the audit folder if one was written, and `timing.json`.

| Option | What it does | Default |
| --- | --- | --- |
| `--configs a,b` | The [configurations](#configurations) to run | `no_skill,with_skill` |
| `--cases a,b` | The fixtures to run | All of them |
| `--repeat N` | Runs per fixture and configuration | 1 |
| `--jobs N` | Runs or gradings at once | 2 |
| `--model <id>` | The auditor's model | Sonnet, or Codex's own default with `--host codex` |
| `--host claude\|codex` | Where the audits run | `claude` |
| `--dry-run` | Build and print, without starting an agent (see above) | Off |
| `--judge-model <id>` | The judge's model. The judge always runs in Claude Code | Opus, so the judge never grades its own model's work |

Each run stops after 60 minutes or $40 of reported usage. Set `RUN_TIMEOUT_MIN` or `MAX_BUDGET_USD` to change that, and say so when reporting a result.

### Follow-up runs

A follow-up audits the fixture's second commit, starting from an earlier audit of its first:

```sh
node evals/audit-receipts/run.mjs run --iteration 7 --configs with_skill --cases <id> --repeat 2
node evals/audit-receipts/run.mjs run --iteration 7 --configs with_skill --cases <id> --followup \
  --since-run workspace/audit-receipts/iteration-7/eval-<id>/with_skill/run-1/outputs
node evals/audit-receipts/run.mjs grade  --iteration 7
```

What the runner does:

1. It builds the fixture's first commit with the same date as the earlier run, so it gets the same commit id that run's audit pinned.
2. It applies `followup/repo/` and deletes what `followup/remove.txt` lists, as a second commit with the fixture's commit message.
3. It copies the earlier run's audit folder into `audits/`, and asks for an audit of what changed since, naming that folder.
4. Results go to `<config>-followup/run-N`, beside the earlier runs.

Only runs made by this version of the runner record the commit date a follow-up needs. The earlier run must also have written exactly one audit folder, so start from a run of a skill that writes one. Add `--dry-run` to check the two commits and the prompt first.

A follow-up is graded on the tree after the second commit. The plants it found are the second commit's (`followUp.newPlanted`). For each first-commit plant, the judge records whether the audit called it fixed, partly fixed or still there, which the report compares with `followUp.earlier`.

### Codex host

`--host codex` runs the audits in Codex CLI (`codex exec`), for the second host in [0.1.2's plan](plans/PLAN-0.1.2.md). The judge still runs in Claude Code.

```sh
node evals/audit-receipts/run.mjs run --iteration 8 --host codex --configs no_skill,with_skill --cases <id> --repeat 2
```

- The skill is copied into the repo's `.agents/skills/`, where Codex finds project skills.
- Codex runs with its own sandbox and approvals off (`--dangerously-bypass-approvals-and-sandbox`), because macOS can't start a sandbox inside another. `sandbox-codex.sb` is the sandbox, and it allows writes only to temp folders, `~/.codex` and caches.
- It runs with `--ignore-user-config`, so the user's config, model choice and MCP servers aren't loaded. Web search, plugins, apps, the browser, computer use and image generation are off.
- Without `--model`, it uses Codex's own default model, which `timing.json` records.
- Codex's system skills (such as `skill-creator`) and skills in `~/.codex/skills` stay visible in both configurations, because Codex has no switch to hide them. `no_skill` means only that `audit-receipts` isn't installed.
- Codex's JSON stream holds only the main agent. So the runner also copies the run's session files from `~/.codex/sessions` into `outputs/sessions/`, and takes tokens, tool calls, subagents and files opened from them. The originals stay in `~/.codex/sessions`, as for any Codex session.
- Usage comes out of the Codex plan, so `cost_usd` is null and there's no dollar cap. Only the 60-minute limit applies. A used-up plan stops the runner as it does for Claude Code.
