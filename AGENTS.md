# AGENTS.md

Mechanical rules live in tests and CI (`dotnet test tests/PyContainer.Aspire.Hosting.Tests`,
`.github/workflows/ci.yml`). This file holds only judgment calls they cannot check.

- Track the latest pycontainer-build release. CI already tests the latest stable PyPI
  release and upstream `main` on every PR, so supporting a newer pycontainer means
  changing the adapter, not adding version fallbacks or changing the workflow's version
  resolution.
- Keep changes scoped to the request. Do not change Aspire versions, workflow logic or
  the sample unless asked; update `README.md` when user-visible behavior changes.
