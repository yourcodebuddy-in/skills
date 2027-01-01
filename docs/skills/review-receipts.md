# Review Receipts

**Code reviews that show their receipts.**

A code review skill for AI agents, for any language or kind of project. It checks each finding against the code before reporting it, rates each one by what would actually go wrong, and says plainly when the code is fine.

**Use it** to review a change, a branch or a pull request. For a whole codebase, an audit skill fits better. It was tested on Python, Go, TypeScript, Ruby and Java pull requests, plus small test changes in other languages.

```markdown
**Verdict: Don't merge yet.** A retry can charge a customer twice.

## Must fix

### 1. A timed-out charge is retried without an idempotency key (`billing/service.py:15`, Confirmed)
What goes wrong: a gateway timeout can follow a successful capture, so the retry charges the customer again.
Evidence: `return gateway.charge(order.customer_id, order.amount_cents)`. A simulated timeout after capture produced two charges.
Fix: pass a stable key, such as the order id, on every attempt.

**Checked:** ran the tests and simulated both failure paths. **Not checked:** nothing relevant. 1 minor point omitted; ask to see it.
```

## Install

```sh
npx skills add yourcodebuddy-in/skills --skill review-receipts
```

Then ask in plain words, such as "review this branch" or "is this OK to merge?". It doesn't replace Claude Code's bundled `code-review`, which stays available as `/code-review`.

**Requirements:** git and a shell, and Python 3 for the checker, with a manual fallback if it's missing. It works best on hosts that can start subagents; otherwise it makes the passes itself.

## How it works

Most review mistakes have a mechanical cause, so the skill tackles them mechanically:

| Problem | What the skill does |
| --- | --- |
| Diff-only blind spots | `diff_context.py` extracts modified/exported symbol names and exact external `file:line` call sites, recent commits on touched files, sibling files, `<base>` rules, matching tests, fast check commands, import cycles, and new deps — and Step 1 runs safe fast static/unit checks before hunting |
| Redundant passes & context rot | Risk-triaged routing (`EARLY_EXIT` for docs/config/tests, `CHEAP_LOCALIZED` for `<=50` prod lines, `FRONTIER_MANDATORY` for sensitive/hub/guard-removing/`>50` prod lines) with orthogonal Pass A (metadata-blind) + Pass B (shuffled-hunk scenario tracer) + Pass C Deep (`>150` prod lines / security) |
| Over-dropping real bugs vs. nit spam | Independent verifier(s) (sharded at `<=3–4` candidates on CLI hosts) apply Asymmetric Proof Obligations (`CITE` vs. Anti-ALIBI & Read-Before-Refute `REFUTE`) and a 2D `T0–T4` impact tier + 5-bit `[01]{5}` VERA checklist (`T3`/`T4` surface as Must/Should fix; `T1`/`T2` go to `LowImpact`; unseen code becomes `Unverifiable`) |
| Invented code or APIs | A script checks every cited line against the real file, and claims about an API must be checked rather than remembered |
| Skipped steps | The same script rejects submitted notes if a changed file or suspicion isn't accounted for. It only helps when it runs: in testing of 1.0.0, runs reached its PASS on 27 of 35 PRs on Sonnet and 22 of 35 on Haiku |
| Minor issues treated as deal breakers | Severity comes from one question: if this merged today and nobody touched it for a month, what exactly goes wrong, and for whom? |
| Contradictory verdicts | The verdict follows a fixed rule based on the findings |
| Overbuilt fixes | Each fix is the smallest change that removes the cause |
| Noise | Minor points are counted but not listed, and you can ask to see them |
| Prompt injection in the code under review | Everything under review is treated as data, and project rules are read from the base branch |
| Code under review that deletes files | It runs code only in a throwaway copy, with its home folder and paths inside a temp directory, and traces anything it can't confine that way |

## What to expect

- **Shorter reports that are mostly real:** on 35 new pull requests, 73% of Sonnet's findings with the skill were real issues, against 50% for Sonnet alone, which listed 64 nits to the skill's 7.
- **But it misses real problems Sonnet alone would raise:** on those pull requests, Sonnet with the skill found 27 of 74 known defects, against 34 without it. On Haiku it found a few more than Haiku alone, 28 against 25. Recall is the main gap.
- **False alarms:** 7% of Sonnet's findings and 16% of Haiku's were wrong on those pull requests. Read Haiku's reports critically.
- **Against published tools:** on 35 benchmark pull requests, graded by a model that wrote none of the reviews, it added about 8 points of F1 to Sonnet, and trails the best published tools by about 13.
- **Time and cost:** about three minutes per pull request in testing, at $0.33 per PR on Sonnet and $0.08 on Haiku as reported for 1.0.0. Trivial changes take one short pass.

## Results

The current version is **2.1.0**, which adds pre-Git hostile-repo & Unicode concealment scanning (`prescan.py`), a 4-layer AST/token fix-diff integrity guard with 2-cycle oscillation breaking (`fix_diff_guard.py`), polyglot import & cross-language contract seam extraction (`_polyglot_core.py`), deterministic Risk Triage (`EARLY_EXIT` / `CHEAP_LOCALIZED` / `FRONTIER_MANDATORY`), `[MOVED]` block & removed-guard/suppression alerts, `--order reverse` Pass B scenario tracing, `--pre-verify`, 2D evidence verification (`Confirmed`/`Likely`/`LowImpact`/`Unverifiable`/`Dependent` + `T0–T4` impact tiers + 5-bit VERA checklist `[01]{5}`), mechanically enforced Anti-ALIBI and Read-Before-Refute checks, `references/hosts.md` & `references/solo-mode.md`, and overhauled `Find`/`Clear` domain checklists. Version **2.0.1** added Bun `.bun/` and workspace/venv prefix normalization for installed library citations plus bounded `:start-end` citation range checking. Version **2.0.0** upgraded `diff_context.py` to surface exact symbol-level call sites, recent git history, related tests, and fast repo check commands, added Step 1 deterministic checks, right-sized hunting passes, and trimmed `SKILL.md` by ~38%; **1.2.0–2.1.0 have not been measured by a model run yet** (50 unit tests and 32 fixture proofs pass, and `--suite fresh3` remains held out). Version 1.1.2 fixed gaps and a contradiction in 1.1.1's text; the [third fresh test](../../evals/review-receipts/RESULTS.md#third-fresh-test) measured 1.1.2 against no skill on 35 new pull requests (totals under What to expect above). Version 1.1.1 rewords 1.1.0 for clarity without changing any rule; on the 32 test changes on Haiku it found 33 of 33 planted problems and gave the right merge advice on 27 of 31. The results below were measured on 1.0.0 and 1.1.0. Version 1.0.0 was measured on 35 real pull requests kept out of development, though the skill was revised once after reading its runs on them. Each row is one run per PR, scored by one judge. See [evals/review-receipts/RESULTS.md](../../evals/review-receipts/RESULTS.md) for the method, the full tables, and the limits.

| On 35 real PRs | Recall | F1 | Reported cost per PR |
| --- | --- | --- | --- |
| Qodo Extended, the top of the 8 published tools we scored | 60.0 | 61.9 | |
| Sonnet + this skill | 61.7 | 55.0 | $0.33 |
| Haiku + this skill | 74.8 | 51.5 | $0.08 |
| Sonnet, no skill | 69.6 | 47.3 | $0.11 |
| Claude Code (CLI, as Martian names it) | 41.7 | 45.5 | |
| Haiku, no skill | 67.8 | 40.2 | $0.01 |

That judge was Claude Sonnet, which also wrote the Sonnet reviews and favored them. Regraded by Claude Opus, which wrote none of them, the gap is wider:

| On the same 35 PRs, graded by Opus | Precision | Recall | F1 |
| --- | --- | --- | --- |
| Qodo Extended | 61.9 | 60.9 | 61.4 |
| Cubic | 62.2 | 60.0 | 61.1 |
| Sonnet + 1.0.0 | 41.6 | 58.3 | 48.6 |
| Sonnet + 1.1.0 | 47.8 | 47.8 | 47.8 |
| Opus + 1.1.0 | 41.5 | 53.0 | 46.6 |
| Opus, no skill | 30.2 | 79.1 | 43.8 |
| Haiku + 1.1.0 | 36.8 | 49.6 | 42.2 |
| Sonnet, no skill | 28.7 | 67.0 | 40.2 |

The skill adds about 8 points to Sonnet, and 1.1.0 trades recall for precision with about the same F1 as 1.0.0. Both trail the leaders by about 13 points. Opus doesn't close the gap: alone it found more known issues than any tool but with many false positives, and the skill's filtering removed real issues nearly as often as false ones. Opus graded its own model's reviews in those rows, which may favor them.

F1 counts anything missing from the benchmark's list of known issues as wrong, but that list is incomplete. Checked against the real code by a stronger model, the same reviews compare like this:

| | Real issues found | False alarms | Invented |
| --- | --- | --- | --- |
| Sonnet + this skill | 116 of 145 | 8 | 2 |
| Qodo Extended | 93 of 108 | 6 | 2 |

Only Qodo Extended got this deeper check among the published tools, and Qodo's findings were more often real (86% vs. 80%). On 32 small test changes across many project types, Sonnet with the skill found all 33 planted problems, with no false alarms, invented claims, or inflated severity, in one run each. Those test changes were also used during development, so treat that as a check, not a score.

**A later test found more false alarms.** On 35 newer PRs from 35 other projects, Claude Opus judged 18% of the Sonnet findings and 15% of the Haiku findings to be false alarms, against the 6% above. Only 65% of Sonnet's findings and 37% of Haiku's were real issues. Expect these higher figures on your own code. See [the fresh test results](../../evals/review-receipts/RESULTS.md#first-fresh-test).

**Version 1.1.0 was compared with 1.0.0 on another 35 fresh PRs,** under rules written in advance, and passed on both models. It wasn't rerun on the benchmark above. One run per PR, with findings outside the answer key checked by Claude Opus:

| On 35 fresh PRs | Findings | Real issues | False alarms | Invented | Known defects found |
| --- | --- | --- | --- | --- | --- |
| Sonnet + 1.0.0 | 46 | 32 | 6 (13%) | 2 | 22 to 25 of 68 |
| Sonnet + 1.1.0 | 39 | 33 | 1 (3%) | 0 | 22 to 23 of 68 |
| Haiku + 1.0.0 | 133 | 50 | 22 (17%) | 6 | 32 of 68 |
| Haiku + 1.1.0 | 69 | 38 | 11 (16%) | 3 | 20 of 68 |

Known defects are counted against an answer key corrected after the test, since the first one also counted fixes to code added after the review. Ranges show where two gradings of the same reviews differed. On Sonnet, 1.1.0's gain is fewer false alarms, not more defects found. On Haiku, 1.1.0 trades recall for fewer findings. On the small test changes, Sonnet with 1.1.0 found 32 of 33 planted problems and gave the right merge advice on 26 of 31, against 33 and 31 for 1.0.0, in one run each. See [the second fresh test results](../../evals/review-receipts/RESULTS.md#second-fresh-test).

## Choosing a model

The main agent's model sets the tradeoff. In 2.1.0, `FRONTIER_MANDATORY` diffs (sensitive paths, hub files, removed guards, suppressions, or `>50` prod lines) and all verifiers use a strong model, while cheaper worker models are confined to `CHEAP_LOCALIZED` (`<=50` prod lines, no risk triggers) diffs (in earlier 1.0–1.1 measurements below, hunting passes ran on Haiku).

- **A mid-tier model such as Sonnet** gives cleaner reports and better merge advice. On fresh PRs, 1.1.0 reported about 1 issue per PR, and Opus judged 3% of them false alarms.
- **A cheap model such as Haiku** costs about a quarter as much. On fresh PRs, 1.1.0 reported about 2 issues per PR, with 16% judged false alarms, and found fewer of the known defects than Sonnet or than Haiku with 1.0.0. Plan to read those reports critically.

## How it was measured

[docs/BENCHMARKING.md](../BENCHMARKING.md) explains the method, and [evals/review-receipts/](../../evals/review-receipts/) holds the test suite: 32 fixtures with proven bugs across many project types, plus the real-PR benchmark.

## Credits

The real-PR test set comes from [Martian's Code Review Bench](https://github.com/withmartian/code-review-benchmark) (MIT). [Cursor](https://cursor.com/blog/building-bugbot) also reported using multiple passes in Bugbot's launch version. Leaving out minor points draws on [Google's code review guide](https://google.github.io/eng-practices/review/) and its "Nit:" convention, and [Conventional Comments](https://conventionalcomments.org/) labels comments as blocking or non-blocking.
