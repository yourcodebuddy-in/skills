# Plan for 0.1.9

Written on 2026-11-30, before any run of 0.1.9.

## The change

Standard mode reads every slice with two independent readers, in opposite orders, where it had one. Deep mode adds a third reader on hotspot slices, as before, so it now has two readers on every other slice too. Quick mode is unchanged. The check now lists any missing reader as `NO RETURN`.

## Why

Measured on the recorded Deep audit of the Mail Quilt editor at 9ab089c, where three Sonnet readers read each of 14 slices independently. A text-only judge (Claude Sonnet 5.5, $0.26) regrouped their 146 verified problems, so that duplicates the lead hadn't merged weren't counted as misses.

| Readers | Share of the problems the three found |
| --- | --- |
| 1 | 50% |
| 2 | 79% |

For the 12 problems at `medium` or above, one reader found 67%. These misses don't depend on where a file comes in the reading order (53%, 46%, 41%, 46% by quarter), on file size, or on slice size. Each problem is found by about half the readers whether its file holds one problem or five, and the readers don't differ by kind of problem. The reviewer brief already asks for the checks that were missed. So the misses look random per reader, and a second independent reader is the lever this data supports. No wording change was tried, because nothing in the data points to one.

## What one run can and can't show

One Standard audit of the development fixture `expense-claims-monorepo` with 0.1.9. 0.1.7 already found 18 of 18 planted problems there, so the run can't show a gain in planted problems found. It checks that:

1. The lead runs both readers on every slice, and the check passes.
2. Nothing gets worse: at least 16 of 18 planted problems, the low end of 0.1.5 to 0.1.7's range, no more than 1 false alarm, and no trap reported.
3. Reader a and reader b, each alone, find different planted problems before verification, by `run.mjs funnel`. This repeats the editor measurement on a fixture.
4. The cost, against 0.1.7's $9.13 on the same fixture. The expected rise is 25% to 45%.

**Release rule:** release if 1 and 2 hold, and the cost is no more than 1.6 times $9.13, which is $14.61. Report 3 and 4 whichever way they go. If the cost is higher, don't release, and report why.
