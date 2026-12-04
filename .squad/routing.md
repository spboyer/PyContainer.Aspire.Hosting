# Work Routing

How to decide who handles what.

## Routing Table

| Work Type | Route To | Examples |
|-----------|----------|----------|
| Hosting API / pycontainer adapter | Gunnar | `src/PyContainer.Aspire.Hosting/`, `WithPyContainerBuild`, build plan, image builder, options |
| Supporting a newer pycontainer-build | Gunnar | Adapter changes for new CLI flags or behavior; no version fallbacks |
| Tests / repository conventions | Bergthora | `tests/PyContainer.Aspire.Hosting.Tests/`, `RepositoryConventionTests`, regression tests |
| CI / release / packaging | Kari | `.github/workflows/`, `eng/pycontainer.ref` bump flow, NuGet packaging, dependency updates |
| Analyzer configuration / review-to-check | Kari | `Directory.Build.props`, `.editorconfig`, turning a recurring review comment into an analyzer rule or convention test |
| Samples / Python app | Hallgerd | `samples/AppHost/`, `samples/api/`, end-to-end recipes |
| Documentation | Flosi | `README.md`, `docs/`, `samples/README.md`, Options table, tested Aspire version |
| Architecture / scope / API design | Njal | Public API changes, trade-offs, triage, priorities |
| Code review | Njal | Independent review gate using `mai-code-2`; authors never self-approve |

Choose one accountable specialist, not co-owners. Scribe, Ralph, Rai and Fact
Checker are bounded support identities, not routing destinations.

Before any dispatch, apply `.squad/model-policy.md`.

## Module Ownership

| Module | Primary | Secondary |
|--------|---------|-----------|
| `src/PyContainer.Aspire.Hosting/` | Gunnar | Njal |
| `tests/PyContainer.Aspire.Hosting.Tests/` | Bergthora | Gunnar |
| `samples/` | Hallgerd | Gunnar |
| `.github/workflows/` | Kari | Bergthora |
| `eng/` | Kari | Gunnar |
| `Directory.Build.props`, `.editorconfig` | Kari | Bergthora |
| `README.md` | Flosi | Gunnar |
| `docs/` | Flosi | Njal |
| `AGENTS.md` | Njal | Bergthora |
| `.squad/config.json`, `.squad/model-policy.md` | Njal | Kari |

## Issue Routing

| Label | Action | Who |
|-------|--------|-----|
| `squad` | Triage: analyze issue, assign one `squad:{member}` label | Njal (Lead) |
| `squad:njal` | Pick up issue and complete the work | Njal |
| `squad:gunnar` | Pick up issue and complete the work | Gunnar |
| `squad:bergthora` | Pick up issue and complete the work | Bergthora |
| `squad:kari` | Pick up issue and complete the work | Kari |
| `squad:hallgerd` | Pick up issue and complete the work | Hallgerd |
| `squad:flosi` | Pick up issue and complete the work | Flosi |
| `review-to-check` | Turn a recurring review comment into an analyzer rule or convention test, then delete the prose | Kari (Bergthora writes any test) |

### How Issue Assignment Works

1. When a GitHub issue gets the `squad` label, **Njal (Lead)** triages it, assigns the right `squad:{member}` label and comments with triage notes.
2. When a `squad:{member}` label is applied, that member picks up the issue in their next session.
3. Members can reassign by removing their label and adding another member's label.
4. The `squad` label is the inbox: untriaged issues waiting for Njal.

## Rules

1. **One accountable owner** — dispatch the smallest sufficient specialist assignment. Add parallel work only for concrete independent deliverables.
2. **Bounded support** — Scribe merges accepted decisions only when needed; no automatic per-task logging or review fan-out.
3. **Quick facts → coordinator answers directly.** Don't spawn an agent for a one-line lookup.
4. **When two agents could handle it**, pick the one whose domain is the primary concern.
5. **"Team, ..." requests coordination, not unlimited fan-out.** Identify owners and dependencies first.
6. **Scope discipline** — follow `AGENTS.md`: no Aspire version, workflow logic or sample changes unless asked; README updates for user-visible behavior.
7. **Documentation impact** — changes to the public API or options require Flosi to check `README.md` and `docs/configuration.md`.
8. **Selected gate** — one independent review gate per change, normally Njal for code and Flosi for docs. Authors never self-approve.
9. **Publication is separate** — no member merges, tags or publishes packages without explicit owner authorization.
10. **Rules live in checks** — express rules as analyzers, types or tests, not prose. Comments explain why, never what or an unexplained workaround. Suppressions name a diagnostic ID with a reason and link an issue. See the 2026-12-04 governance decision in `.squad/decisions.md`.
11. **Review-to-check** — a reviewer who would leave the same comment a second time files a `review-to-check` issue instead of repeating it.
