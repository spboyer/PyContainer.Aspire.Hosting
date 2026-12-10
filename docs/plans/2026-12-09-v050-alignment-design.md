# pycontainer-build v0.5.0 alignment

## Scope and decisions

Implements the release alignment in [#26](https://github.com/spboyer/PyContainer.Aspire.Hosting/issues/26).
Pin `eng/pycontainer.ref` to `6bbfd3b7c2bd4406a0fbcfc086e98772bde8faa4`,
the [v0.5.0 tag](https://github.com/spboyer/pycontainer-build/releases/tag/v0.5.0)
published on PyPI, and align the README and directly related installation recipes
with `0.5.0`. Preserve Aspire versions, CI workflow logic, the public API, and
sample code.

## Compatibility rationale

The [upstream changes](https://github.com/spboyer/pycontainer-build/compare/1a525cc5fa1fb9eceefefdc0f3b77a915290ed78...6bbfd3b7c2bd4406a0fbcfc086e98772bde8faa4)
are additive: opt-in copy-only multi-stage `stages`/`copy_from` configuration,
postponement of the `--allow-pdm-filename-only` removal to v0.6.0, and config
warnings printed by `validate`.

The adapter uses none of these. `PyContainerBuildPlan.CreateConfigToml` emits no
`stages` or `copy_from` tables, the adapter never passes
`--allow-pdm-filename-only`, and it does not invoke `validate`. Existing build and
push arguments are unchanged, so no adapter code or test change is required.

## Copy-only stages

The adapter does not expose copy-only stages. Surfacing them would be new,
unrequested public API and is out of scope for this alignment.

## Validation gate

Run locally:

```powershell
python -m unittest discover -s eng/tests -v
dotnet test tests\PyContainer.Aspire.Hosting.Tests
dotnet build samples\AppHost
uv tool run --from pycontainer-build==0.5.0 pycontainer --help
```

All must pass before handoff. Full CI against the resulting PR head remains a
gate before merge.

## Upstream authorization ownership

The upstream dispatch HTTP 403 recurred for this release. It is still tracked in
[#24](https://github.com/spboyer/PyContainer.Aspire.Hosting/issues/24); do not
change workflow logic or credentials as part of #26.
