# Testing Where It Matters: Aligning Tests with Bugs in AI Agent Frameworks

Replication package for the paper in `paper/paper.pdf`.

**What the study does.** We take 38 open-source Python frameworks for building LLM agents and compare,
for each part of an agent (13 components such as memory stores, tools or configuration), its share of
the test suite with its share of verified bug fixes. We do this at two snapshots, June 2025 and
November 2026, and also compare testing patterns with an earlier study of the same frameworks
(Hasan et al., EMSE 2026) and with 391 agent applications.

## Setup

1. Python 3.10 or newer, then `pip install -r requirements.txt`.
2. Download `tests.db` (419 MB, all extracted tests and mined commits; too big for GitHub) from
   Zenodo: https://doi.org/10.5281/zenodo.25401155. Put it at `data/1_collect/tests.db`.
3. Run every command from this folder (the project root).

Steps 5–7 need only `data/`. Steps 1, 2 and 6.2 also need the framework clones in `repos/`
(step 1.2 makes them; about 5 GB).

## Folders

| Folder | What is in it |
|---|---|
| `scripts/N_*/` | the code of step N, numbered in run order |
| `data/N_*/` | what step N produces (same numbers) |
| `docs/` | `labeling_prompt.md` (the codebook: 13 components, 10 patterns, bug-fix rules), `severity_rubric.md`, `rater_guide.pdf` |
| `original_study/` | framework and application lists published by the original study (input to step 1) |
| `paper/` | the paper (LaTeX source and PDF); it reads its figures from `data/7_figures/` |

## Run order

**Step 1: collect** (slow, needs network; the database it builds is the one on Zenodo)

| Command | Does | Output |
|---|---|---|
| `python3 scripts/1_collect/1_filter_frameworks.py` | reproduces the original study's framework filter (107 → 41) | printed counts |
| `python3 scripts/1_collect/2_clone_repos.py` | clones the 38 frameworks at their June 2025 commit | `repos/` |
| `python3 scripts/1_collect/3_extract_tests.py` | extracts all June 2025 test functions | `tests.db` (`tests`), `test_counts.csv` |
| `python3 scripts/1_collect/4_mine_apps.py` | clones each application at its June 2025 commit and extracts its tests | `tests.db`, `app_counts.csv` |
| `python3 scripts/1_collect/5_mine_bugs_2025.py` | mines candidate bug-fix commits up to 14 June 2025 | `tests.db` (`bugs`) |
| `python3 scripts/1_collect/6_mine_bugs_2026.py` | mines candidate bug-fix commits from 15 June 2025 to Nov 2026 | `tests.db` (`bugs_now`) |
| `python3 scripts/1_collect/7_extract_tests_2026.py` | moves `repos/` to the Nov 2026 commits and extracts all tests again | `tests.db` (`tests_now`) |
| `python3 scripts/1_collect/8_record_commits.py` | records the exact framework commits of both snapshots | `framework_commits.csv` |
| `bash scripts/1_collect/9_record_app_commits.sh` | records the exact June 2025 commit of each application | `app_commits.csv` |

The commit lists (`data/1_collect/framework_commits.csv`, `app_commits.csv`) are already included.
Steps 1.2, 1.4 and 1.7 check out exactly those commits, so the code is the same as ours even though
the projects keep changing. Applications that have since been deleted are marked in `app_commits.csv`.

**Step 2: sample** (random samples, written as blank label sheets in `data/2_sample/`)

`1_sample_tests_2025.py`, `2_sheet_tests_2025.py`, `3_sample_tests_2026.py`, `4_sample_apps.py`,
`5_sheet_apps.py`, `6_sample_bugs_2025.py`, `7_sample_bugs_2026.py` (run each as `python3 scripts/2_sample/<name>`).

**Step 3: label** (no script). An LLM labeled each sampled test (component, patterns) and each sampled
commit (real bug fix or not, component, severity) with `docs/labeling_prompt.md` and
`docs/severity_rubric.md`. The labels, each with a one-line reason, are in `data/3_label/`:
`tests_2025_labeled.xlsx`, `tests_2026_labeled.xlsx`, `apps_2025_labeled.xlsx`, `bugs_2025_labeled.xlsx`,
`bugs_2026_labeled.xlsx`, `severity_2025.csv`, `severity_2026.csv`.

**Step 4: validate** (human check of the AI labels)

| Command | Output (`data/4_validate/`) |
|---|---|
| `python3 scripts/4_validate/1_blind_sheet.py` | `blind_sheet.xlsx` (no AI labels), `ai_key.xlsx` |
| `python3 scripts/4_validate/2_rater_guide.py` | `docs/rater_guide.pdf` |
| `python3 scripts/4_validate/3_agreement.py` | `agreement_summary.csv` (kappa), `agreement_disagreements.csv` |
| `python3 scripts/4_validate/4_check_agreement.py` | `agreement_check.csv` (independent recomputation of every kappa, interval and Wilson interval; flags any mismatch) |

Rater 2's answers are `rater2_tests.csv` and `rater2_bugs.csv`. The earlier check that the paper also
reports (Rater 1: pattern Jaccard 0.86 and earlier kappas) is in `scripts/4_validate/round1/` and
`data/4_validate/round1/`.

**Step 5: results**

| Command | Answers | Output (`data/5_results/`) |
|---|---|---|
| `python3 scripts/5_results/1_rq1_rq2_tests.py` | RQ1, RQ2 | `patterns.csv`, `components.csv` |
| `python3 scripts/5_results/2_rq1_rq2_apps.py` | RQ1, RQ2 | `apps_patterns.csv`, `apps_components.csv` |
| `python3 scripts/5_results/3_rq3_rq4_labels.py` | RQ3, RQ4 | `bugs_vs_tests_*.csv`, `components_over_time*.csv` |
| `python3 scripts/5_results/4_rq4_patterns.py` | RQ4 | `patterns_over_time*.csv` |
| `python3 scripts/5_results/5_growth_activity.py` | RQ4 | `tests_per_framework.csv`, `framework_activity.csv` |
| `python3 scripts/5_results/6_fix_with_test.py` | RQ3, RQ4 | `fix_with_test_by_period.csv` |

**Step 6: robustness**

| Command | Output (`data/6_robustness/`) |
|---|---|
| `python3 scripts/6_robustness/1_severity_gap.py` | `severity_*.csv` |
| `python3 scripts/6_robustness/2_size_complexity.py` | `size_complexity_by_file.csv` |
| `python3 scripts/6_robustness/3_weighted_gap.py` | `size_complexity_by_component.csv`, `weighted_gap.csv` |
| `bash scripts/6_robustness/4_run_coverage_chunks.sh ...` | coverage reports in `coverage/` (setup per framework in `coverage/README.md`) |
| `python3 scripts/6_robustness/5_coverage.py` | `coverage_by_file.csv`, `coverage_by_component.csv` |
| `python3 scripts/6_robustness/6_coverage_join.py` | `weighted_gap_coverage.csv` |
| `python3 scripts/6_robustness/7_human_label_sensitivity.py` | `sensitivity_summary.csv`, `sensitivity_components.csv` |
| `python3 scripts/6_robustness/8_gap_ci.py` | `gap_ci.csv` (95% bootstrap intervals for every gap, both periods, with and without the three largest frameworks) |

**Step 7: figures**

`python3 scripts/7_figures/1_figures.py` draws the six data figures into `data/7_figures/`.

Scripts never overwrite an existing output: to run a step again, move its outputs away first.

## Where each paper result comes from

| Paper | File |
|---|---|
| Table 2 (datasets) | `data/1_collect/*.csv`, `data/2_sample/`, `data/5_results/bugs_vs_tests_summary.csv` |
| Table 3 (framework activity) | `data/5_results/framework_activity.csv` |
| Table 4 (agreement) | `data/4_validate/agreement_summary.csv` |
| Table 5, Figure 3 (RQ1) | `patterns.csv`, `apps_patterns.csv` |
| Table 6, Figure 4 (RQ2) | `apps_components.csv` |
| Table 7, Figure 5 (RQ3, RQ4) | `bugs_vs_tests_2025.csv`, `bugs_vs_tests_2026*.csv`, `bugs_vs_tests_summary.csv` |
| Table 8, Figure 6 (RQ4 patterns) | `patterns_over_time.csv`, `patterns_over_time_no_top3.csv`, `tests_per_framework.csv` |
| Table 9, Figure 7 (RQ4 components) | `components_over_time*.csv` |
| Figure 8 (fix-with-test) | `fix_with_test_by_period.csv` |
| Table 10 and Section 5.5 | `data/6_robustness/` |
| Section 4.5 sensitivity | `data/6_robustness/sensitivity_*.csv` |
