# Releasing

A release is one PR, opened by a workflow. Once it's merged into `develop`, you run the
[Release workflow](workflows/release.yml), which publishes it. Neither workflow runs on
its own, so ordinary merges never release anything.

| Step | Who |
| --- | --- |
| Add a line under `## Unreleased` in `CHANGELOG.md` in each PR | The PR's author (the CHANGELOG Check enforces it, except for Dependabot) |
| Choose the version and start the release | You: run the Prepare release workflow |
| Check the notes and add the Dependabot updates in the release PR | You, or whoever you ask, then you merge it |
| Start the Release workflow | You: run it on `develop` after merging the release PR |
| Run the tests, tag `vX.Y.Z`, publish the GitHub release with its notes | Release workflow |
| Move `v1` to the new release | Release workflow |
| List the release on GitHub Marketplace | You, one checkbox (GitHub only offers it in the release form) |


## In every PR

Add a line about the change under `## Unreleased` in `CHANGELOG.md`, under a
`### Added`, `### Changed`, `### Fixed`, `### Removed`, `### Security`, `### Documentation`
or `### Developer & Internal Changes` heading. These lines become the release notes.


## Releasing a version

1. Pick the version, following [Semantic Versioning](https://semver.org/):
    * patch (`1.5.1`): fixes only,
    * minor (`1.6.0`): new inputs, outputs or features that existing workflows keep working with,
    * major (`2.0.0`): changes that need users to edit their workflows. Also change the
      `@v1` examples in `README.md` to `@v2`,
    * pre-release (`2.0.0rc1`): published as a GitHub pre-release, and `v1` doesn't move.

2. In the Actions tab, open Prepare release, click Run workflow on `develop`, and enter
   the version without the `v` (e.g. `1.6.0`). It opens the PR "Release v1.6.0", which
   turns the lines under `## Unreleased` into the `v1.6.0` section of `CHANGELOG.md`.
   Its description lists the Dependabot PRs merged since the last release.

3. In that PR, check the notes, and add a line for each Dependabot update worth
   mentioning (Dependabot PRs skip the CHANGELOG Check).

4. Merge it.

5. In the Actions tab, open Release and click Run workflow on `develop`. On `develop`'s
   newest commit it:
    * runs the tests,
    * creates the tag `v1.6.0`,
    * publishes the GitHub release `v1.6.0`, marked Latest, with that version's notes from
      `CHANGELOG.md` and the list of commits since the previous release,
    * moves `v1` to it, so workflows using `@v1` get the new release.

6. To show the new version on GitHub Marketplace, open the release on the
   [Releases page](https://github.com/VatsalJagani/pytest-cov-action/releases), click
   Edit, tick "Publish this Action to the GitHub Marketplace" and click Update release.
   GitHub only offers this in the release form. It only changes which version the
   Marketplace page shows: `@v1` users get the new release in step 5 either way.

The version lives only in `CHANGELOG.md`: its newest section is the version the Release
workflow publishes. When that version is already released, Release says so and does
nothing. You can also prepare a release by hand on a branch with
`python3 .github/scripts/release.py prepare 1.6.0` and open the PR yourself.


## Things to know

* The Prepare release workflow needs the repository setting "Allow GitHub Actions to
  create and approve pull requests" (Settings, Actions, General, Workflow permissions).
* GitHub doesn't run the PR checks on a PR opened by a workflow, so the Prepare release
  workflow starts the Test workflow on the release branch itself. Its results show on
  the PR. The Release workflow runs the tests again before tagging.
* If something merges into `develop` while the release PR is open, run Prepare release
  again with the same version. It rebuilds the release PR from the new `develop`, so
  add any changes you made in the PR again.


## If a release fails

Nothing is pushed until the tests pass and the notes are written, so a failure there
leaves nothing to clean up: fix it in a PR, merge it and run Release again. Each step of
the Release workflow runs only if it isn't done yet, so if it fails later (e.g. after
pushing the tag), run it again to finish the remaining steps.

The workflow also stops with an error if `CHANGELOG.md` names a version older than the
newest release, instead of publishing it as Latest and moving `v1` back.
