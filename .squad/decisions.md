# Squad Decisions

## Active Decisions

### 2026-12-04: Team cast and model policy

- **By:** Shayne Boyer (via Squad init)
- **What:** Cast the team from Njáls saga (Njal, Gunnar, Bergthora, Kari, Hallgerd, Flosi) following the microsoft/waza team structure. Authoring uses Copilot Fusion (`hydrafusion`, `hydrafusion-max` for Njal); reviews use `mai-code-2`; Scribe and Ralph use `mai-code-2-flash`. See `.squad/model-policy.md`.
- **Why:** Match the waza team definition and model policy; MAI models fit review and bounded support work.

### 2026-12-08: Role-specific completion evidence gates

- **By:** Shayne Boyer
- **What:** Fact Checker, Bergthora, Njal, Kari and Flosi charters each carry a plain-rule completion evidence gate adapted from pstack skills (cursor/plugins@ecaecf2, MIT). No skill dependencies, new agents or roster changes.
- **Why:** The gated microsoft/waza weekly review pilot filed only reproduced issues (microsoft/waza#1252, #1253, #1254), held back 2 unproven hypotheses and avoided 1 duplicate; the prior ungated run filed 4 unreproduced proposals.

## Governance

- All meaningful changes require team consensus
- Document architectural decisions here
- Keep history focused on work, decisions focused on direction

### Rules live in checks, not prose (2026-12-04)

- **By:** Shayne Boyer
- **What:**
  - Express every repository rule as an analyzer setting, a type or a test. Build analyzers run at `AnalysisLevel` `latest-recommended` with code style enforced and warnings as errors (`Directory.Build.props`, `.editorconfig`).
  - Comments explain *why*. They never restate *what* the code does, never record a workaround without its reason, and never hold commented-out code; git history keeps old code.
  - `TODO`, `FIXME` and `HACK` comments must link an issue (`#123` or an issues URL).
  - Every suppression (`#pragma warning disable`, `[SuppressMessage]`) names specific diagnostic IDs and gives a reason that links the issue that will remove it. Project-level `NoWarn` lists specific IDs only. No blanket disables.
  - Public API keeps `///` XML docs; CS1591 stays an error for the packable library.
  - A review comment you would leave a second time becomes a `review-to-check` issue that turns it into an analyzer rule or a test.
- **Enforced by:** `RepositoryConventionTests.AnalyzerPolicyIsEnforcedInBuild` and `RepositoryConventionTests.SourceCommentsFollowThePolicy`. IDE0079 (unnecessary suppression) is an error in the IDE; the CLI build cannot run it.
- **Why:** Prose rules drift and are reviewed by hand every time; deterministic checks fail fast and explain the fix.
