# pycontainer-build v0.4.2 alignment

## Scope and decisions

Implements the minimal release alignment in [#23](https://github.com/spboyer/PyContainer.Aspire.Hosting/issues/23).
Pin `eng/pycontainer.ref` to `1a525cc5fa1fb9eceefefdc0f3b77a915290ed78`,
the verified [v0.4.2 tag](https://github.com/spboyer/pycontainer-build/releases/tag/v0.4.2),
and align the README and directly related installation recipes with `0.4.2`.
Preserve Aspire versions, CI workflow logic, the public API, and sample code.
Broader console-script mapping is unrequested behavior and is excluded.

## Compatibility rationale

The [upstream changes](https://github.com/spboyer/pycontainer-build/compare/4289ee80aa39380f8dc4fbabcd805df228a3e1cd...1a525cc5fa1fb9eceefefdc0f3b77a915290ed78)
add callable `module:function` project-script detection, including `src` layouts,
and keep `--dry-run --push` a no-mutation preview.

`PyContainerBuildPlan.CreateConfigToml` supplies an explicit `[build].entrypoint`.
Upstream `ImageBuilder._entrypoint` returns that configured value before calling
`resolve_project_entrypoint`, so the new callable launcher, source-root detection,
and inherited-command clearing do not alter this adapter's entrypoint path.
Existing script/module/executable mapping remains unchanged; this alignment does
not claim new callable console-script support.

`PyContainerImageBuilder.BuildAsync` adds `--push --registry` for publishing,
but the adapter exposes no dry-run option and does not generate `--dry-run`.
The upstream preview fix therefore requires no adapter change.
Inspection found no coupling defect: retain existing regression coverage rather
than add tests that merely assert release constants.

## Validation gate

Run locally:

```powershell
python -m unittest discover -s eng/tests -v
dotnet test tests\PyContainer.Aspire.Hosting.Tests
dotnet build samples\AppHost
```

All three must pass before handoff. Independent `mai-code-2` review and full CI
against the resulting PR head remain parent-owned gates before merge; local
validation alone is not end-to-end publish evidence.

## Upstream authorization ownership

[#24](https://github.com/spboyer/PyContainer.Aspire.Hosting/issues/24) tracks the
upstream dispatch authorization failure: the sender token receives HTTP 403 before
delivery. Remediation belongs to the upstream sender's token/installation
authorization owner, not to this repository's receiving workflow.
Do not change workflow logic or credentials as part of #23.
