# AGENTS.md

Mechanical rules live in tests and CI (`dotnet test tests/PyContainer.Aspire.Hosting.Tests`,
`.github/workflows/ci.yml`). This file holds only judgment calls they cannot check.

- Track the latest pycontainer-build release. CI already tests the latest stable PyPI
  release and upstream `main` on every PR. To support a newer pycontainer, change the
  adapter; do not edit `eng/pycontainer.ref`, the workflow's version resolution, or add
  version fallbacks. The CI bump job owns the pin.
- The adapter's contract is the `pycontainer` CLI flags and `[build]` keys. Before
  emitting a new flag, confirm it exists in pycontainer-build's CLI; a new flag the adapter
  depends on should also be added to upstream `tests/test_aspire_contract.py`.
- Bump PRs (`chore/bump-pycontainer`) merge only with a `ci/pycontainer-validation`
  success on their exact head SHA. Never push to that branch, re-dispatch validation for a
  different SHA, or treat an older head's status as valid.
- Keep changes scoped to the request. Do not change Aspire versions, workflow logic or
  the sample unless asked; update `README.md` when user-visible behavior changes.
