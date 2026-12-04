# PyContainer.Aspire.Hosting Squad Model Policy

Effective 2026-12-04. Mirrors the microsoft/waza Squad model policy. This project
policy takes precedence over the generic model selection and silent fallback
guidance in Squad's managed templates.

The team prefers Copilot Fusion for authoring and MAI models for review and
bounded support work.

## Resolve the assignment before selecting its model

1. **Review:** use `mai-code-2` (MAI Code 2) for every Squad review assignment
   (code, technical, claim/evidence and Responsible AI), whichever member
   reviews. This takes precedence over the member's authoring model. Copilot
   Fusion may route to any family, including MAI, so for Fusion or MAI authors
   state in the review record that family independence is unproven. Never review
   with the author's exact model: if the author used `mai-code-2`, review with
   `hydrafusion-max`.
2. **Other assignments:** use `.squad/config.json`'s `agentModelOverrides` by
   lowercase member ID, then `defaultModel`. Charters document the same choices.
3. An explicit user request to change the policy wins.

| Work | Preferred model | Members |
|------|-----------------|---------|
| Architecture, triage and lead planning | `hydrafusion-max` | Njal |
| Independent code, technical, claim and evidence review | `mai-code-2` | Njal or another qualified non-author |
| C# hosting library and pycontainer adapter | `hydrafusion` | Gunnar |
| Tests and repository conventions | `hydrafusion` | Bergthora |
| CI, release and engineering infrastructure | `hydrafusion` | Kari |
| Samples and Python app integration | `hydrafusion` | Hallgerd |
| Documentation | `hydrafusion` | Flosi |
| Bounded decision merging and work monitoring | `mai-code-2-flash` | Scribe, Ralph |
| Responsible AI review and evidence verification | `mai-code-2` | Rai, Fact Checker |

`hydrafusion` and `hydrafusion-max` are the Copilot Fusion model IDs advertised
by the Copilot app's per-spawn `task` model parameter. Where a host exposes
Fusion only as an Auto routing tier, select model `auto` with tier `hydrafusion`
and report that `hydrafusion-max` was not selectable. `mai-code-2` and
`mai-code-2-flash` are MAI model IDs advertised by the same parameter.

## Availability and fallbacks

- Verify against the current host's advertised models; a valid ID does not prove
  entitlement or availability.
- Authoring: try the other Fusion ID, then `mai-code-2` (which then needs a
  `hydrafusion-max` reviewer).
- Mechanical support work: try `mai-code-2-flash`, then `mai-code-1.1-flash`.
- If `mai-code-2` is unavailable for review, report the blocker and get a
  decision; never silently substitute the author's model.
- Retry only confirmed model-availability failures, each candidate at most once,
  and surface any fallback actually used. Ask before using a provider outside
  the Fusion and MAI candidates.
- On hosts without per-spawn model control, report that limitation; a charter
  or JSON preference does not change the host's actual model.

## Maintaining the policy

Keep `.squad/config.json`, charters and `.squad/team.md` aligned. Do not add
unsupported runtime configuration keys. After `squad upgrade`, reapply the short
project policy hook under "Per-Agent Model Selection" in
`.github/agents/squad.agent.md`.
