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
| One reading misses bugs at random | One reviewer per part, plus reviewers that follow 2 to 6 trust-boundary flows across multi-slice repos (0 in Quick or 1-slice repos), such as "can a request reach another tenant's data?". Flows are written as neutral questions so they don't steer the reviewer |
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
| **Deep** | Standard, plus two readers (`a`, `b`) on risk-weighted runtime hotspots, `PEER` reviewers on largest/hotspot runtime files, and a mandatory system reviewer (`SYS`) |

Ask for **two readers** to have every part read twice, independently. In one audit of a real codebase, one reader found half of what three found together, and two found 79%. It costs more: $12.75 against $9.13 on a test project. No test has shown that the whole audit is better for it.

A verifier from another model family is used only if you offer one, since it sends your code to that vendor.

**Follow-up**, at any depth, audits only the files changed since an earlier audit. It says for each earlier finding and lesson whether it's fixed, partly fixed or still there. Its measured runs cost $4.50 to $5.56, about 60 to 70% of a full audit, and worked for 9 to 14 minutes.

## What to expect

- **On a real codebase:** a Standard audit of a 37,600-line TypeScript backend read and noted all 307 files and verified 180 findings, in 41 minutes for $35, with one reader per part. Its one finding at the release bar was reproduced by hand.
- **Against a plain request (`0.3.1` unseen holdout on 2 brand-new fixtures, `agy` Neon):** `0.3.1` caught **28/28 (100%)** planted problems (vs `26/28` plain), **3/3** tests & layering (vs `2/3`), **1/1** repeated-mistake systemic lesson (`87%` sound vs `0/1` plain and `0/1` on `0.2.1`), **0 nits**, **0/10 traps**, and cut severity inflation **`9.5×`** (`2%` vs `19%` plain and `7%` on `0.2.1`), reading `100%` of files with `0` unchecked claims.
- **Token & time tradeoff:** full Standard mode used **`5.8×` more tokens** (`649.0K` vs `112.7K`) and **`4.7×` more time** (`14.5 min` vs `3.1 min`) than plain `no_skill`. On small `<3K`-LOC repos, plain Neon already hits `26/28` (`7/7` bar) in 3 minutes — use `Quick` or `Gate` mode when speed and token budget matter more than full multi-agent verification and systemic lessons.
- **Weak spots:** `0.3.1` still produced `1` false alarm on the unseen holdout (misstating a real `node:sqlite` `NaN -> NULL` HTTP 500 crash as a 200-row cap bypass), vs `0` on `0.2.1` and `2` plain.

## Results

The current version is **0.3.1** (building on `0.3.0`'s pre-Git hostile-repo scanning, polyglot architecture/perf pre-scanners, expanded `inventory.md` checks, `FIX`-stripped anti-anchoring verifier inputs, mechanical Anti-ALIBI & Read-Before-Refute checks, `CAUSE`/`CLUSTER` Verified Merge, 4-dimension Area Health, 4-Wave Remediation Plans, minified `findings.json`/`--sarif`, `agents/openai.yaml`, `solo-mode.md`, and `Find`/`Clear` checklists with deterministic CI failure-masking detection in `inventory.py` and a No Memory-Only External Refutation rule in `verifier.md`).

On 2 brand-new unseen holdout fixtures (`parcel-dispatch-service` + `grant-review-monorepo`, `28` planted, `7` bar, `10` traps, built blind to `skills/audit-receipts/`, `agy` `gemini-4-neon-medium` worker, blind `gemini-4-neon-high` judge, `repeat=1`, [PLAN-0.3.1.md](../../evals/audit-receipts/plans/PLAN-0.3.1.md)):

| Unseen holdout (`2` fixtures, `agy` Neon) | Planted / Bar | Extra valid | Repeated lesson | FA / Fabricated / Nits | Severity off | Files opened | Mean time / tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `no_skill` (clean-room) | 26/28 · 7/7 | 22 | 0/1 | 2 / 0 / 3 | 19% (10) | 98% | 3.1 min / 112.7K |
| `v0.2.1` | **28/28** · 7/7 | 17 | 0/1 | **0** / 0 / 0 | 7% (3) | 100% | 10.8 min / 603.3K |
| **`0.3.1`** | **28/28** · **7/7** | **22** | **1/1** (`87%` sound) | 1 / 0 / **0** | **2% (1)** | **100%** | 14.5 min / 649.0K |

`0.3.1` passed 3 of 4 pre-registered bars (`28/28` planted, `7/7` bar, `1/1` repeated-mistake lesson, `2%` severity off, `0/10` traps, `0` nits, `100%` files opened, `0` unchecked claims) and partially missed Bar 2's `<= 0.2.1` FA sub-clause (`1` FA vs `0` on `0.2.1`, from misstating a real `node:sqlite` HTTP 500 bug's consequence). Full Standard mode costs `5.8×` the tokens of `no_skill` (`649.0K` vs `112.7K`) on `<3K`-LOC repos; single-repeat synthetic offline fixtures on one host/model family. All 114 script tests and 13/14 fixture proofs pass (`expense-claims-monorepo` `export-quadratic` ran 10k rows in 141 ms vs its 190 ms floor on fast CPUs). See [evals/audit-receipts/RESULTS.md](../../evals/audit-receipts/RESULTS.md) for earlier 0.1.0–0.2.1 measurements and full details.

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
