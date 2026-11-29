# Contributing

## Add a skill

1. Copy `template/SKILL.template.md` to `skills/<name>/SKILL.md`. The folder name and the `name` field must match, in lowercase letters, numbers and hyphens.
2. Add its test suite in `evals/<name>/`, and record what it showed in `evals/<name>/RESULTS.md`. [docs/BENCHMARKING.md](docs/BENCHMARKING.md) explains the method.
3. Add a page at `docs/skills/<name>.md`, and a row in the README's skill table.
4. Add an entry to `CHANGELOG.md`.
5. Run `node scripts/check-skills.mjs`.

## Rules for every skill

- **It stands alone.** People install one skill at a time, so don't refer to other skills or to files outside its folder.
- **It works for any project.** Don't assume a language, a framework or this repo. Use examples from more than one kind of project.
- **It stays small.** The installer copies the whole folder to users, so tests, fixtures and benchmark data go in `evals/<name>/`. Keep `SKILL.md` under 500 lines and about 5,000 tokens, and move long reference material to `references/`.
- **It works without a specific host.** Name a host's tool only as an example, and say what to do where it isn't available.
- **Its claims are measured.** Say how each number was produced, and publish weak results as plainly as strong ones.

## Change a skill

1. Measure the change as [docs/BENCHMARKING.md](docs/BENCHMARKING.md) describes, tuning only on development data.
2. Raise `metadata.version` in the skill's frontmatter.
3. Update, in the same pull request:
   - `evals/<name>/RESULTS.md`, with the new numbers and what they can't show;
   - `docs/skills/<name>.md`, so its "What to expect" and "Results" describe the new version;
   - the README's row for the skill, if its headline changed;
   - `CHANGELOG.md`.

A skill's name is permanent once released, because people install it by name.

## Keep the skill list flat

Skills live directly in `skills/<name>/`. Large collections sometimes group them, as in `skills/engineering/<name>/`, and the skills CLI finds both. Group them only once the list is too long to scan, because moving a skill changes its path.
