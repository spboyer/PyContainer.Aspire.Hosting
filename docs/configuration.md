# Hosting API and configuration

The public API lives in `Aspire.Hosting`. Reference the hosting project from
your AppHost, not from the Python app. See [getting started](../README.md#getting-started)
and the [runnable sample](../samples/README.md).

## Resource extension

```csharp
IResourceBuilder<T> WithPyContainerBuild<T>(
    this IResourceBuilder<T> builder,
    Action<PyContainerBuildOptions>? configure = null)
    where T : PythonAppResource;
```

The method returns the same resource builder, so normal Aspire configuration
continues to work. Use it with `AddPythonApp`, `AddPythonModule` or
`AddUvicornApp`. Their image entrypoints are respectively `python <script>`,
`python -m <module>` and `python -m uvicorn`. Aspire supplies application
arguments at deployment time; they are not baked into the image entrypoint.

In **run mode**, the method returns without even invoking `configure`. Python
still runs locally with Aspire's usual tooling. In **publish mode**, the last
call's options replace earlier options; calls do not merge. The adapter replaces
the image build and push pipeline actions just before the pipeline starts,
retaining their ordering except for the container-runtime readiness check.

## Options

These are the complete adapter options, not the complete pycontainer CLI API.

| Property | Default | Behavior |
| --- | --- | --- |
| `Command` | `"pycontainer"` | Executable name on `PATH` or absolute executable path. No shell is used: do not put arguments or shell syntax in this string. |
| `CommandArguments` | empty list | Arguments inserted **before** `build`. Each list item is one argument; do not add shell quoting. This get-only list is mutable via `Add`. |
| `BaseImage` | `null` | Nonblank values become `--base-image`. Otherwise pycontainer chooses the base from the app's Python metadata. Use a base compatible with the target platform and staged CPython wheels. |
| `Platform` | `null` | Nonblank override, otherwise the compute target, otherwise `linux/amd64`. Supported targets are `linux/amd64` and `linux/arm64`, one per image. Multi-platform compute requests are rejected unless overridden. |
| `IncludeDependencies` | `true` | Stage target wheels from `requirements.txt`, otherwise export `pyproject.toml` through uv. `false` skips staging and export; the base image must already supply any dependencies. |

For example:

```csharp
builder.AddUvicornApp("api", "../api", "main:app")
    .WithUv()
    .WithContainerRegistry(registry)
    .WithPyContainerBuild(options =>
    {
        options.BaseImage = "python:3.12-slim";
        options.Platform = "linux/arm64";
    });
```

### Running the builder through Python or uv

With pycontainer-build installed in a particular Python environment:

```csharp
options.Command = "python"; // Or the absolute path to that environment's interpreter.
options.CommandArguments.Add("-m");
options.CommandArguments.Add("pycontainer.cli");
```

With uv, without a globally installed pycontainer command:

```csharp
options.Command = "uv";
options.CommandArguments.Add("tool");
options.CommandArguments.Add("run");
options.CommandArguments.Add("--with");
options.CommandArguments.Add("pip");
options.CommandArguments.Add("--from");
options.CommandArguments.Add("pycontainer-build==0.7.0");
options.CommandArguments.Add("pycontainer");
```

This becomes `uv tool run --with pip --from pycontainer-build==0.7.0 pycontainer build ...`.
The explicit `pip` dependency makes pip available in uv's isolated tool
environment for target-wheel staging. Pin a reviewed release or commit for
repeatable builds. See upstream's [uv guide](https://github.com/spboyer/pycontainer-build/blob/main/docs/uv.md).
The sample's [configuration recipe](../samples/README.md#configure-the-builder)
runs this exact invocation through AppHost configuration.

`CommandArguments` is a launcher prefix, **not** an escape hatch for arbitrary
`build` flags: the adapter appends `build` after it.

## Dependencies and generated files

1. If `IncludeDependencies` is false, no requirements are staged.
2. Otherwise `requirements.txt` wins, even if a `pyproject.toml` or `uv.lock` exists.
3. Otherwise a `pyproject.toml` triggers `uv export --no-dev --no-hashes
   --no-emit-project`. An existing `uv.lock` adds `--frozen`; without one uv
   resolves dependencies and can write a new lockfile.
4. With neither file, no dependencies are staged.

The adapter does not install the application itself as a Python distribution.
The source directory is the build context, with `/app` as the image working
directory. Generated image environment includes `PYTHONUNBUFFERED=1` and
`PYTHONDONTWRITEBYTECODE=1`. Use Aspire's `WithEnvironment` for runtime
configuration; never bake registry credentials or application secrets into files.

Host `.venv`, `venv`, `env` and `.pycontainer-aspire` directories are excluded.
uv exports temporary requirements into
`<app>/.pycontainer-aspire/<resource>/requirements.txt`, removed after the build
or push, including on failure. Different resources can share an app directory.

The generated config is `<AppHost>/obj/pycontainer/<resource>/pycontainer.toml`;
the OCI layout is its sibling `image` directory. These files are build outputs,
not source configuration. Push invokes another build with `--push --registry`,
using upstream's layer cache rather than consuming the earlier OCI layout.

## Registry and deployment configuration

Use `WithContainerRegistry(registry)` to select explicitly. Otherwise the adapter
uses the deployment target's registry or a single registry target. Missing or
ambiguous registries fail with an actionable error. An empty endpoint (Aspire's
local registry target) is unsupported; a reachable TLS registry on `localhost`
with a nonempty endpoint is usable, as CI demonstrates.

Image repository and deploy tag come from Aspire's `ContainerImageReference`,
not from `CommandArguments`. Credentials are inherited by the pycontainer
process. See the upstream [authentication guide](https://github.com/spboyer/pycontainer-build/blob/main/docs/AUTHENTICATION.md)
for supported credential providers and precedence.

The adapter does not add a compute environment. Add one using your usual Aspire
integration for `aspire deploy`; a registry-only AppHost can build and push but
does not deploy a running service. Aspire-provisioned Azure Container Registry
still has a Docker/Podman login step outside this adapter.

## Upstream features versus hosting features

The adapter runs the CLI with an explicitly generated `--config` file. An
application's `pycontainer.toml` or `[tool.pycontainer]` section is **not merged**
into that generated file. Do not edit the file under `obj`; it is overwritten.

Recent upstream capabilities such as SBOM generation, image signing, base-image
signature verification, root extras selection, installer selection, registry
mirrors and image-user overrides are **not exposed as hosting options**.
Upstream defaults still apply when the adapter does not override them; do not
assume an option from an upstream release is automatically configurable here.
For dependency extras today, provide a resolved `requirements.txt` containing
the desired dependencies. For other unsupported build settings, use pycontainer
directly or retain Aspire's Dockerfile path instead of `WithPyContainerBuild`.

With pycontainer-build 0.7.0, run `pycontainer test` directly against a built OCI
layout to check its files and metadata offline. This is a separate step, not
an automatic Aspire publish gate. See the [sample verification recipe](../samples/README.md#verify-the-oci-layout-offline).
The upstream [stage diagnostics](https://github.com/spboyer/pycontainer-build/blob/v0.7.0/docs/multi-stage.md#debugging-stages)
apply to copy-only stage builds. Hosting does not configure those stages or
expose `--debug-stages` or `--debug-dir`; use the standalone CLI for that workflow.

The integration's CLI contract is tested against the pinned upstream commit,
the latest stable release and upstream `main`; see [compatibility validation](../README.md#staying-in-sync-with-pycontainer-build).

## Troubleshooting

| Symptom | Action |
| --- | --- |
| `Could not start 'pycontainer'` or `'uv'` | Install the executable on the AppHost process's `PATH`, or select a specific builder interpreter using the options above. Restart the AppHost after changing `PATH`. |
| Dependency staging cannot find pip | Install pip in the interpreter that runs pycontainer; for uv tool runs include `--with pip`. |
| Wheel resolution fails | Check that dependencies offer CPython wheels for the selected Linux architecture. Host virtualenvs and source-only distributions cannot replace target wheels. |
| Push authentication or TLS failure | Check the resolved registry endpoint, credentials and certificate trust in the builder's environment. Do not disable TLS verification. |
| No registry / multiple registries | Add a remote registry and select it with `WithContainerRegistry`. |
| Unsupported archive or container-files destination | Remove that setting or remove `WithPyContainerBuild` to use Aspire's default builder. |
| Python entrypoint annotation cannot be read | Use the tested Aspire version; report incompatible versions rather than changing the generated entrypoint. |
| Command exits zero but no image appears | Inspect pipeline task errors and verify the image in the registry. AppHost exit status alone is not proof of a successful publish. |
