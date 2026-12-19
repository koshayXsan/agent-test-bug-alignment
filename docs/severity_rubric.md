# Bug-fix severity rubric (used to rate every verified bug fix, 2025 and 2026)

Approved by Josh on 6 Dec 2026. The ratings were made by Claude (AI rater), the same rater that labeled the components. They were not checked by a human, and the paper reports this as a limitation.

## Input
For each verified bug fix (rows with an empty `notes` column in `data/bug_label_sheet_filled.xlsx` and `data/bug_now_label_sheet_filled.xlsx`):
- the commit message,
- the changed files,
- the first ~500 characters of the diff (whitespace compressed).

## Scale
Rate the impact of the bug that the commit fixes, as it would affect a user of the framework.

**3 = high.** The framework crashes, hangs or cannot run in normal use; it gives a wrong result without warning; it loses or corrupts data; or there is a security problem (secret leak, injection, missing authorization). This also covers a core feature that is broken for all users.

**2 = medium.** A feature behaves wrongly only in some cases: one provider, model, option, platform or version; an edge case; or a performance problem. A workaround exists. This is also the default when the evidence does not clearly support 1 or 3.

**1 = low.** Cosmetic or developer-facing only: wording of logs, warnings or error messages; typing or type hints; docs and examples; lint and style; or problems that only affect the framework's own tests or CI.

## Decision rules
1. Rate the bug, not the size of the fix: a one-line fix can be severity 3.
2. Base the rating on evidence in the message or diff. Do not assume an impact that is not stated or visible.
3. If two levels fit, pick the one with more evidence. If the evidence is unclear, pick 2.
4. An exception raised on a normal call path counts as a crash (3). An exception only on an unusual input or option counts as 2.
