# Changelog

Each PR adds a line about its change under Unreleased. When a version is released, those
lines become its notes here and on its GitHub release. See [RELEASING.md](.github/RELEASING.md).

## Unreleased

### Developer & Internal Changes

* Releases now start from the Prepare release workflow, run by hand with the new version, instead of release-please. It opens a release PR that turns the lines under Unreleased into that version's notes. After the PR is merged, running the Release workflow by hand tags the release, publishes it on GitHub with those notes and moves `v1` to it; neither workflow runs on its own. A check now makes sure each PR adds its line here, except Dependabot's.

## [1.5.0](https://github.com/VatsalJagani/pytest-cov-action/compare/v1.4...v1.5.0) (2026-12-08)


### Features

* A shorter job summary: one status line, a table of counts, and collapsible sections for each failure's traceback, the skipped tests and the coverage by file. Very long output is cut down so the summary stays under GitHub's 1 MiB limit.
* New outputs: `tests_passed`, `coverage_passed`, `coverage_percentage`, `total_tests`, `passed_tests`, `failed_tests`, `skipped_tests` and `errors`.
* Error annotations for failed tests, for coverage below `pytest_cov_failure_threshold`, and for a missing or unreadable results or coverage file.
* `v1` now moves to each new release, so `@v1` always gets the latest 1.x release.


### Bug Fixes

* Skipped tests were counted as passed.
* `pytest_results_add_to_job_summary` and `pytest_cov_add_to_job_summary` were ignored. They now work.
* The `error` output was never set. It is now `true` when tests or the coverage check failed.
* Fixed crashes when a failure or error has no traceback text, when a coverage package has no files, and when a test case or coverage line is missing an attribute such as `classname`, `time` or `hits`.
* The action no longer checks out your repository, a step it never used that could fail on pull requests from forks.
* The action no longer switches the rest of your job to Python 3.11. It runs on Python 3.13 in its own virtual environment instead.


### Removed

* The `stdout` and `stderr` outputs, which were never set.


### Security

* The action's Python dependencies are pinned by hash, and Dependabot keeps them up to date. XML reports are read with `defusedxml`, and `actions/setup-python` is pinned to a commit SHA.

## v1.4 (2026-03-19)

- Fixed a crash when a coverage package or file has no lines.

## v1.3 (2025-10-20)

- The job summary is built with github-action-toolkit's `JobSummary` class, with small layout changes.

## v1.2 (2025-10-04)

- Same code as v1.1.

## v1.1 (2025-09-20)

- Rebuilt on the github-action-toolkit library.

## v1 (2024-03-17)

- First version of the GitHub action with use-case of adding Pytest-report and Pytest-cov-report to GitHub action step summary.
