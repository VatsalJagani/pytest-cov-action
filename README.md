# pytest-cov-action

[![Test](https://github.com/VatsalJagani/pytest-cov-action/actions/workflows/test.yml/badge.svg)](https://github.com/VatsalJagani/pytest-cov-action/actions/workflows/test.yml)

Turn your pytest results and coverage report into a clean summary on the GitHub Actions run page.

- ✅ Pass, fail, error and skip counts at a glance
- 🔎 Each failure with its message, and the full traceback one click away
- 🟢 Coverage against your minimum, with a per-file breakdown
- 🚦 Fails the step when tests fail or coverage is too low, and exposes the numbers as outputs


## Quick start

```yaml
- name: Run tests
  run: pytest --junitxml=junit/test-results.xml --cov --cov-report=xml:junit/coverage.xml

- uses: VatsalJagani/pytest-cov-action@v1.5
  if: ${{ always() }}   # report even when tests fail
  with:
    pytest_results_file: junit/test-results.xml
    pytest_cov_file: junit/coverage.xml
```

The coverage report is optional: leave out `pytest_cov_file` to report tests only.

![Tests passing](images/pytest_passing.png)

![Tests failing](images/pytest_failing.png)


## Inputs

| Input | Default | What it does |
| --- | --- | --- |
| `pytest_results_file` | required | JUnit XML from `pytest --junitxml=…` |
| `pytest_cov_file` | none | Cobertura XML from `pytest --cov-report=xml:…` |
| `pytest_cov_failure_threshold` | `70` | Fail when coverage (%) is below this. Use `0` to never fail on coverage. |
| `pytest_results_add_to_job_summary` | `true` | Add the test results to the job summary |
| `pytest_cov_add_to_job_summary` | `true` | Add the coverage report to the job summary |
| `show_passing_test_cases` | `false` | Also list passing tests (collapsed) |


## Outputs

| Output | Example |
| --- | --- |
| `tests_passed` | `true` when nothing failed or errored |
| `coverage_passed` | `true` when coverage meets the threshold |
| `coverage_percentage` | `87.50` |
| `total_tests`, `passed_tests`, `failed_tests`, `skipped_tests`, `errors` | `120`, `117`, `2`, `0`, `1` |
| `error` | `true` when tests or the coverage check failed |

Use them in later steps, for example `${{ steps.report.outputs.coverage_percentage }}` with `id: report` on this step.


## Troubleshooting

**The step fails although every test passed.** Coverage is below `pytest_cov_failure_threshold` (70% by default). Raise your coverage, or lower the threshold, for example `pytest_cov_failure_threshold: 0`.

**No summary appears when tests fail.** Add `if: ${{ always() }}` to this step, so it runs after a failed test step.


## Security

- The action reads only the two report files. It doesn't check out your repository or use your token.
- It runs in its own Python virtual environment, so your job's Python and packages are left as they were.
- Its Python dependencies are pinned with hashes, and the XML is parsed with `defusedxml`.
- For the strongest guarantee, pin the action to a full commit SHA instead of a tag.


## Examples

See [public repositories using this action](https://github.com/VatsalJagani/pytest-cov-action/network/dependents).


## Release notes

### v1.5
* A cleaner, shorter job summary: one status line, a counts table, and collapsible tracebacks, skipped tests and per-file coverage.
* Fixed: skipped tests were counted as passed.
* Fixed: a crash on failures or errors with no traceback text, and on coverage packages with no files.
* `pytest_results_add_to_job_summary` and `pytest_cov_add_to_job_summary` now work.
* New outputs with the test counts and coverage. The `stdout` and `stderr` outputs, which were never set, are removed.
* Clear error annotations for failed tests, low coverage and missing or unreadable report files.
* No longer checks out the repository, a step it never used that could fail on pull requests from forks.
* Runs on Python 3.13 in an isolated virtual environment, with hash-pinned dependencies.

### v1
* First version of the GitHub action with use-case of adding Pytest-report and Pytest-cov-report to GitHub action step summary.
