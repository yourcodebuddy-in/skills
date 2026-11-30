# Agent Skills

Skills that make AI coding agents check their own work. Each finding is tested against the code before it's reported, and each skill is measured before release, with weak results published as plainly as strong ones.

Each skill is a plain [Agent Skills](https://agentskills.io) folder, so any agent that supports the format can load it.

## Skills

| Skill | Use it to | What to expect | Details |
| --- | --- | --- | --- |
| [review-receipts](skills/review-receipts/SKILL.md) | Review a change, branch or pull request | On 35 new pull requests, 73% of its Sonnet findings were real issues, against 50% for Sonnet alone, but it found fewer known defects: 27 of 74 against 34. It trails the best review tools by about 13 points of F1 | [How it works and how it did](docs/skills/review-receipts.md) |
| [audit-receipts](skills/audit-receipts/SKILL.md) | Audit a whole codebase, or recheck an earlier audit | On test projects, versions since 0.1.3 found 15 to 18 of 18 planted problems, where a plain request found 11 to 14. On a real 37,600-line backend, a Standard audit read all 307 files and verified 180 findings in 41 minutes, for $35. Since 0.1.9 Standard reads every part twice: on real code two readers found 79% of what three did, against 50% for one, at 40% more cost on a test project | [How it works and how it did](docs/skills/audit-receipts.md) |

Each skill's page says how it works, how it was tested, and where it falls short.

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

Each skill stands alone, so install only the ones you want.

## Repo layout

```text
skills/<name>/          What users install. Copied whole, so it stays small
docs/skills/<name>.md   Each skill's page: how it works and how it did
evals/<name>/           How each skill is measured, and the full results. Never installed
docs/BENCHMARKING.md    How we measure a skill, and what we learned doing it
template/               Starting point for a new skill
scripts/                Repo checks
workspace/              Local run data. Git-ignored
```

## Contributing

[CONTRIBUTING.md](CONTRIBUTING.md) says how to add or change a skill.

## License

[MIT](LICENSE). Third-party notices are in [NOTICE.md](NOTICE.md).
