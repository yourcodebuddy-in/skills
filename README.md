# Agent Skills

Agent skills built to work on any project and measured before release. Each one is a plain [Agent Skills](https://agentskills.io) folder, which any agent that supports the format can load. Each skill's results say which agents it was actually tested on.

## Skills

| Skill | What it does | Details |
| --- | --- | --- |
| [review-receipts](skills/review-receipts/SKILL.md) | Reviews code and checks each finding against the code before reporting it, with a severity based on what would actually go wrong | [Docs and results](docs/skills/review-receipts.md) |
| [audit-receipts](skills/audit-receipts/SKILL.md) | Audits a whole codebase, reading every file, checks each finding against the code, scores each area with the reasons behind every point lost, and proposes guards against repeated mistakes | [Docs and results](docs/skills/audit-receipts.md) |

### How review-receipts was tested

Version 1.0.0 was tested on 35 real pull requests from Sentry, Grafana, Cal.com, Discourse and Keycloak, using Martian's open Code Review Bench and our own judge, with one run per PR. These PRs were kept out of development, though the skill was revised once after reading its runs on them.

| | With no skill | With review-receipts |
| --- | --- | --- |
| Sonnet: overall score (F1) | 47.3 | 55.0 |
| Sonnet: issues reported per PR | 6.5 | 4.1 |
| Haiku: overall score (F1) | 40.2 | 51.5 |
| Haiku: known issues found | 67.8% | 74.8% |

Of the 8 published tools we scored with the same judge, the top one scored 61.9, so this isn't the leader on overall score. That judge was Claude Sonnet, which also wrote the Sonnet reviews and favored them. Regraded by Claude Opus, Sonnet with 1.0.0 scored 48.6, Sonnet with 1.1.0 scored 47.8, and Sonnet with no skill 40.2, against 61.4 for the top tool, Qodo Extended. So the skill helps, but trails the leaders by about 13 points. A stronger reviewer didn't close the gap: Opus with 1.1.0 scored 46.6, and Opus alone 43.8. [Full results, limits and method](evals/review-receipts/RESULTS.md).

**A later test found more false alarms.** On 35 newer PRs from 35 other projects, with one run per PR, 1.0.0 scored higher than no skill on Haiku (F1 30.6 vs. 19.4), and about the same on Sonnet (31.0 vs. 29.3, within the judge's own variation). These use an answer key corrected after the test, because the first one also counted fixes to code added after the review. But Claude Opus judged 18% of its Sonnet findings and 15% of its Haiku findings to be false alarms, well above the 6% measured on Sonnet in the table's test. Expect the higher figure on your own code. [Fresh test results](evals/review-receipts/FRESH-TEST-RESULTS.md).

**Version 1.1.0 was compared with 1.0.0 on another 35 fresh PRs,** under rules written in advance, and passed on both models. Opus judged 3% of the Sonnet findings to be false alarms, against 13% for 1.0.0. On Haiku it was 16% against 17%, but Haiku also found fewer of the known defects, 20 of 68 against 32 on the corrected key. On Sonnet both versions found about the same number, 22 to 25 of 68. On the benchmark above, 1.1.0 and 1.0.0 scored about the same. [Second fresh test results](evals/review-receipts/FRESH-TEST-2-RESULTS.md).

### How audit-receipts was tested

The current version is 0.1.6. Every version is tested with Claude Sonnet auditing and Claude Opus judging. The tests use projects with proven planted problems, each built by an agent that never saw the skill's development runs.

**0.1.5** was built from where recorded audits lost problems: of 75 misses, 63 were problems the reviewer read past without raising. Each change was tested on the step it changes:

- **An inventory the script counts.** It lists dependencies used once or never, unused package entry points, unimported files, duplicate tests and import cycles that exist at run time. On 9 test projects it found all 21 planted problems of those kinds and none of the traps, with no model involved. The duplicate test it catches was missed in 7 of 11 earlier audits.
- **A fresh agent for the sweep for repeated mistakes.** Run on its own against a recorded audit whose lead had missed two repeats, it found both in 8 of 8 runs.
- **Full audits.** Two full audits found 15 and 16 of 18 planted problems, with no false alarms. On a real 37,600-line TypeScript backend, a Standard audit read and noted all 307 files and verified 180 findings, in 41 minutes for $35. Its one finding at the release bar was reproduced by hand.

**0.1.6** fixes what that real audit showed. The skill asked for proof from installed library code but gave no way to quote it, so the check rejected 9 such quotes and 10 findings had to be verified again. Library quotes now have a form the check verifies against the installed copy. Three small format slips no longer fail the check, and the sweep is split across parallel agents, since one sweep agent took 11 of the audit's 41 minutes. These changes are covered by the script's tests. The time saved is expected, not yet measured.

**0.1.3** was the last version compared whole against others, on a 3,397-line TypeScript monorepo with 18 planted problems, two runs each:

| | With no skill | 0.1.1 | 0.1.3 |
| --- | --- | --- | --- |
| Planted problems found | 27 of 36 | 34 of 36 | 33 of 36 |
| Other real problems found | 19 | 88 | 76 |
| False alarms or invented claims | 0 | 2 | 0 |
| Lesson for the repeated mistake | 0 of 2 | 0 of 2 | 2 of 2 |
| Time and cost per audit | 3.5 min, $0.61 | 17 min, $7.64 | 19.1 min, $7.46 |

All three found all 8 problems at the release bar, so the skill's gain is in the rest, at more than 10 times the cost. Whole-audit comparisons stopped after 0.1.4. One version varies by up to 4 planted problems from run to run, so two runs each can't tell versions this close apart.

Two known weak spots:
- Lessons for a repeated mistake are unreliable when reviewers raise every instance themselves.
- It still sometimes misses a test that can't fail.

[Full results, limits and method](evals/audit-receipts/RESULTS.md).

## Install

Install one skill:

```sh
npx skills add yourcodebuddy-in/skills --skill review-receipts
```

Or choose from a list:

```sh
npx skills add yourcodebuddy-in/skills
```

This uses the open [skills CLI](https://github.com/vercel-labs/skills), which needs Node 22.20 or later. Add `-g` to install for all your projects. To install by hand, copy a folder from `skills/` into your agent's skills folder, such as `.claude/skills/` or `.agents/skills/`.

Each skill stands alone, so you only need the ones you want.

## Repo layout

```text
skills/<name>/          What users install. Copied whole, so it stays small
evals/<name>/           How that skill is measured, with its results. Never installed
docs/skills/<name>.md   The skill's page for people
docs/BENCHMARKING.md    How we measure skills, and what we learned
template/               Starting point for a new skill
scripts/                Repo checks
workspace/              Local run data. Git-ignored
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for how to add or change a skill.

## License

[MIT](LICENSE). Third-party notices are in [NOTICE.md](NOTICE.md).
