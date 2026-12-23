# pycontainer-build for Aspire (experimental)

Aspire can already publish .NET projects as container images without a
Dockerfile or a running Docker daemon. This adapter brings the same experience
to Aspire Python apps: one call replaces the Dockerfile build and push for a
Python resource with [pycontainer-build](https://github.com/spboyer/pycontainer-build), so `aspire publish`,
`aspire deploy` and `aspire do push` need neither Docker nor Podman.

`aspire run` is unchanged. In run mode `WithPyContainerBuild` does nothing.

```csharp
var registry = builder.AddContainerRegistry("registry", "ghcr.io", "my-org");

builder.AddUvicornApp("api", "../api", "main:app")
    .WithUv()
    .WithContainerRegistry(registry)
    .WithPyContainerBuild();
```

There is no Dockerfile and no pycontainer configuration file. Everything is
inferred from the Aspire model:

| Image setting | Source |
| --- | --- |
| Entrypoint | The resource's Aspire entrypoint: `AddPythonApp` → `python <script>`, `AddPythonModule` → `python -m <module>`, `AddUvicornApp`/executables → `python -m <executable>` |
| Arguments | Supplied by the deployment target, exactly as for the generated Dockerfile |
| Dependencies | `requirements.txt` if present, otherwise `uv export` of `pyproject.toml` (`--frozen` when `uv.lock` exists) |
| Base image | `python:<version>-slim` from `requires-python`, chosen by pycontainer |
| Platform | The compute environment's requested platform, otherwise `linux/amd64` |
| Registry and tag | Aspire's registry resolution and deploy tag (`ContainerImageReference`) |
| Output | `<AppHost>/obj/pycontainer/<resource>/image` (OCI layout) |

## Getting started

Start with the [runnable FastAPI sample](https://github.com/spboyer/PyContainer.Aspire.Hosting/blob/main/samples/README.md) for local run,
OCI-only build, remote push and configured-builder recipes. The
[API and configuration reference](https://github.com/spboyer/PyContainer.Aspire.Hosting/blob/main/docs/configuration.md) covers every public
option, dependency selection, supported resource types and troubleshooting.

### Requirements

- .NET 10 SDK for the AppHost and Python 3.11 or later for the sample.
- Tested with Aspire `13.6.5`; earlier versions have published security
  advisories.
- `pycontainer` on `PATH` in the environment that runs the AppHost, with `pip`
  available to its interpreter (dependency staging installs target wheels).
  Install the published package from PyPI:

  ```powershell
  python -m pip install pycontainer-build
  ```

  CI tests the exact latest stable GitHub release published on PyPI (currently
  `0.7.0`) as well as the pinned and current upstream commits. For reproducible
  installs, pin the version reported in the CI run summary.

  To use a checkout or a specific interpreter:

  ```csharp
  .WithPyContainerBuild(o =>
  {
      o.Command = "python";
      o.CommandArguments.Add("-m");
      o.CommandArguments.Add("pycontainer.cli");
  });
  ```

- `uv` on `PATH` for `pyproject.toml` projects without `requirements.txt`.
- Registry credentials that pycontainer can find: `REGISTRY_USERNAME` and
  `REGISTRY_PASSWORD`, `GITHUB_TOKEN` for `ghcr.io`, `~/.docker/config.json`,
  or the Azure CLI for `*.azurecr.io`.

Install [`PyContainer.Aspire.Hosting`](https://www.nuget.org/packages/PyContainer.Aspire.Hosting)
version `0.1.2` or later in your AppHost project. Version `0.1.2` requires
YamlDotNet `18.1.2` or later to address [GHSA-r5w3-c3gf-w53h](https://github.com/advisories/GHSA-r5w3-c3gf-w53h).
To use this checkout instead, reference `src/PyContainer.Aspire.Hosting/PyContainer.Aspire.Hosting.csproj`
with `IsAspireProjectResource="false"`, as the sample does.

Maintainers: see the [NuGet release setup and recovery instructions](https://github.com/spboyer/PyContainer.Aspire.Hosting/blob/main/docs/releasing.md).

For an AppHost at `samples/AppHost`, the reference is:

```xml
<ProjectReference Include="..\..\src\PyContainer.Aspire.Hosting\PyContainer.Aspire.Hosting.csproj"
                  IsAspireProjectResource="false" />
```

The AppHost must also reference `Aspire.Hosting.Python` at the tested version.
The extension and options use the `Aspire.Hosting` namespace. Paths such as
`../api` are relative to the AppHost directory, not the shell's working directory.

## Options

| Option | Default | Purpose |
| --- | --- | --- |
| `Command`, `CommandArguments` | `pycontainer`, empty prefix | Executable and separate arguments placed before `build`; no shell syntax |
| `BaseImage` | inferred | Override the base image |
| `Platform` | compute environment, then `linux/amd64` | `linux/amd64` or `linux/arm64` |
| `IncludeDependencies` | `true` | Stage target-compatible dependencies |

See the [full reference](https://github.com/spboyer/PyContainer.Aspire.Hosting/blob/main/docs/configuration.md) for examples using a specific
Python interpreter or a pinned uv tool environment. The adapter generates its
own configuration; it does not merge an app's `pycontainer.toml` or
`[tool.pycontainer]`. Upstream features such as signing, SBOMs and image-user
overrides are not exposed by this hosting API.

With pycontainer-build 0.7.0 or later, you can [verify the generated OCI layout
offline](samples/README.md#verify-the-oci-layout-offline) after building it.

## How it works

In publish mode Aspire turns a Python resource into a container resource whose
`build-<name>` and `push-<name>` pipeline steps call the container runtime.
`WithPyContainerBuild` replaces those two steps just before the pipeline runs.
The replacements keep the original names, tags and dependencies, so compute
environments that wait on the push still order correctly. Only the
`check-container-runtime` dependency is dropped. The build step writes an OCI
layout. The push step runs `pycontainer build --push --registry <reference>`,
reusing pycontainer's layer cache.

Host virtualenvs (`.venv`, `venv`, `env`) are always excluded because they
contain host binaries. Dependencies are installed for the Linux target instead.

## Limitations

- **Azure Container Registry with Aspire's Azure provisioning still needs a
  container CLI.** Aspire's `login-to-acr-<name>` step runs `docker login` (or
  Podman) before any push. Registries added with `AddContainerRegistry` have no
  such step. An `*.azurecr.io` endpoint added that way should authenticate
  through pycontainer's Azure CLI support, but that path is not yet validated.
- The entrypoint is read from an internal Aspire annotation by reflection. A
  breaking Aspire change fails the build with a clear error rather than
  silently producing a different image. The adapter is tested against 13.6.5.
- A local registry target (empty endpoint) is rejected: pycontainer pushes
  only to remote registries.
- Resources that copy files from other images (`PublishWithContainerFiles`)
  and archive destinations are rejected.
- An existing `Dockerfile` in the app directory is ignored once
  `WithPyContainerBuild` is used.
- Console-script executables run as `python -m <executable>`, so the package
  must be runnable as a module (uvicorn, gunicorn, flask, etc.).
- Dependency staging is wheel-only CPython for `linux/amd64` and
  `linux/arm64`. See the pycontainer README for details.
- `uv export` creates `uv.lock` when the project has none.
- The push step rebuilds the image instead of reusing the `build-<name>`
  output.

Changes in Aspire that would remove the workarounds: a public Python
entrypoint annotation, and a pluggable image builder and registry login that do
not assume a container CLI.

## Sample and validation

`samples/` contains a uv-based FastAPI app and an AppHost. To push it to a
registry, first install the requirements and configure registry credentials
as described above. Run from the repository root:

```powershell
${env:Parameters__registry-endpoint} = 'ghcr.io'
${env:Parameters__registry-repository} = '<owner>'
dotnet run --project samples\AppHost -- --operation publish --step push --output-path out
```

Unit tests run offline. They also check repository conventions: the pin is a
full commit SHA, Aspire versions agree across projects and this README, workflow
actions are pinned to commit SHAs, and every public option is documented in the
Options table:

```powershell
dotnet test tests\PyContainer.Aspire.Hosting.Tests
```

The publish path was validated end to end on Windows with Aspire 13.6.5:
with no `docker` or `podman` on `PATH`, `--step push` built the sample and
pushed it to a TLS `registry:2`. The pulled image (linux/amd64, entrypoint
`python -m uvicorn`) then served HTTP 200. Docker was used only to host the
test registry and run the result.

## Staying in sync with pycontainer-build

The adapter runs the `pycontainer` CLI, so the contract is its flags and
`[build]` keys, not a library API.

- `eng/pycontainer.ref` pins the pycontainer-build commit this repository is
  tested against.
- CI (`.github/workflows/ci.yml`) runs the unit tests, then an end-to-end
  publish on Linux against the pinned commit, latest stable PyPI release, and
  current pycontainer `main`. It resolves the release once, verifies the
  corresponding PyPI version is available and not yanked, and installs that
  exact version without falling back. It pushes the sample to a TLS `registry:2`
  with `docker` and `podman` replaced by failing stubs, then runs the pushed
  image and requires HTTP 200.
- The `main` leg runs on pushes, pull requests, daily, on demand, and when
  pycontainer-build sends either a `pycontainer-updated` or
  `pycontainer-released` repository dispatch. An updated event carries
  `{"sha": "<40-character commit>"}` and keeps the target at that commit. A
  release event carries `{"tag": "v<version>", "sha": "<40-character commit>",
  "version": "<version>"}`; CI resolves the tag in
  `spboyer/pycontainer-build`, peels annotated tags, and requires the payload
  SHA to match the tag commit before using it.
- Repository-dispatch runs add an event-target leg when that verified target
  differs from current upstream `main`, so the exact updated or release commit
  is validated before a bump is proposed without replacing the separate
  upstream-`main` coverage.
- After compatibility validation, the serialized bump job compares the
  current `eng/pycontainer.ref` with the event target and only advances when
  GitHub reports `ahead`. Identical, behind, and diverged targets are skipped.
  The job re-reads `main` and checks an already open bot bump PR while holding
  non-cancelling concurrency, so older delivery cannot overwrite a newer pin.
  Release events target the verified release SHA rather than a newer upstream
  `main`; upstream `main` remains a separate matrix leg. Successful forward
  updates still open or update `chore/bump-pycontainer`; CI never pushes a pin
  directly to `main`.
- pycontainer-build's `tests/test_aspire_contract.py` fails if a flag or key
  the adapter uses changes, so breaking changes are caught upstream first.

For maintainer setup, configure the upstream `spboyer/pycontainer-build`
repository's dispatch sender with a `DOWNSTREAM_DISPATCH_TOKEN` secret that
can create repository dispatch events in
`spboyer/PyContainer.Aspire.Hosting`. The downstream workflow never accepts
payload values as shell code: payload fields are read from the event into
environment variables, then validated by the standard-library helper before
use.

Automated bump pull requests receive a pending `ci/pycontainer-validation` status,
then CI is dispatched against the exact PR head. It verifies the expected SHA
against both the workflow ref and the live PR before and after the tests, and
also requires the PR pin to equal the recorded pycontainer target, even if
upstream `main` has advanced since the release event. It publishes a success
or failure status linked to that run. A later force-push cannot inherit a
status from an earlier head. Dispatch runs on the bump branch, so it cannot
open another bump PR. Repository review and Actions approval
requirements are not changed; if GitHub pauses a run for approval, its status
remains pending until an authorized maintainer approves it.

## License

[MIT](https://github.com/spboyer/PyContainer.Aspire.Hosting/blob/main/LICENSE)
