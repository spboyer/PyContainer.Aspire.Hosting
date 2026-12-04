# Squad Team

> .NET Aspire hosting integration that builds Python app images with pycontainer-build

## Project Context

- **Owner:** Shayne Boyer
- **Stack:** C# / .NET Aspire hosting (primary), Python sample app, GitHub Actions
- **Description:** `WithPyContainerBuild` lets an Aspire AppHost build and publish Python app container images with pycontainer-build instead of a Dockerfile
- **Repository:** spboyer/PyContainer.Aspire.Hosting
- **Universe:** Njáls saga (Nordic names from the Icelandic saga)
- **Current model policy:** `.squad/model-policy.md`; assignments persist in `.squad/config.json`
- **Created:** 2026-12-04

## Coordinator

| Name | Role | Notes |
|------|------|-------|
| Squad | Coordinator | Routes work, enforces handoffs and reviewer gates. Does not generate domain artifacts. |

## Members

| Name | Role | Charter | Preferred Model | Status |
|------|------|---------|-----------------|--------|
| Njal | Lead / Architect | `.squad/agents/njal/charter.md` | `hydrafusion-max` | ✅ Active |
| Gunnar | Hosting Library & pycontainer Adapter | `.squad/agents/gunnar/charter.md` | `hydrafusion` | ✅ Active |
| Bergthora | Test & Repository Conventions | `.squad/agents/bergthora/charter.md` | `hydrafusion` | ✅ Active |
| Kari | CI, Release & Engineering Infrastructure | `.squad/agents/kari/charter.md` | `hydrafusion` | ✅ Active |
| Hallgerd | Samples & Python App Integration | `.squad/agents/hallgerd/charter.md` | `hydrafusion` | ✅ Active |
| Flosi | Documentation & Developer Experience | `.squad/agents/flosi/charter.md` | `hydrafusion` | ✅ Active |

## Built-in Support

Support identities are not specialist issue-routing destinations. Activate them
only for bounded work.

| Name | Role | Charter | Preferred Model |
|------|------|---------|-----------------|
| Scribe | Decision Merger | `.squad/agents/scribe/charter.md` | `mai-code-2-flash` |
| Ralph | Work Monitor | `.squad/agents/ralph/charter.md` | `mai-code-2-flash` |
| Rai | Responsible AI Reviewer | `.squad/agents/rai/charter.md` | `mai-code-2` |
| Fact Checker | Evidence & Claim Verification | `.squad/agents/fact-checker/charter.md` | `mai-code-2` |

## AI-only Membership

Squad members and work-routing targets are AI agents only. Shayne Boyer remains
the project owner and decides scope, approvals and merges. The @copilot coding
agent is not a Squad member or routing destination.

## Key Decisions

See `.squad/decisions.md`. Notable:

- **Models (2026-12-04):** Copilot Fusion (`hydrafusion`, `hydrafusion-max` for Njal) for authoring, `mai-code-2` for reviews, `mai-code-2-flash` for Scribe and Ralph. Mirrors microsoft/waza's model policy.
