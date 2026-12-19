# FastAPI hosting sample

One AppHost demonstrates both the zero-option adapter and an optionally
configured builder. It uses the hosting project directly; no package feed,
Dockerfile or pycontainer config is needed.

Run commands from the **repository root**. These examples use PowerShell.
Install the [.NET 10 SDK](https://dotnet.microsoft.com/download/dotnet/10.0),
[Python 3.11 or later](https://www.python.org/downloads/) and
[uv](https://docs.astral.sh/uv/getting-started/installation/).
The AppHost uses Aspire 13.6.5. Docker/Podman is not needed for this sample's
local Python run, image build or remote push.

## Run locally

```powershell
dotnet run --project samples\AppHost
```

Open the dashboard URL printed by Aspire (including its login token), then open
the `api` endpoint shown there. Aspire allocates the API port dynamically.
`GET /` returns:

```json
{"message":"Hello from an image built by pycontainer-build"}
```

This is the same response locally and in the published image; the wording does
not mean the local process is containerized. The launch profile supplies local
dashboard and telemetry endpoints over loopback HTTP (development only,
`ASPIRE_ALLOW_UNSECURED_TRANSPORT=true`). Stop the AppHost with Ctrl+C. Registry
parameters are needed for the publish pipeline, and pycontainer is not called in
run mode. Aspire can serve Python over HTTPS locally; if the development
certificate is not trusted yet, run `dotnet dev-certs https --trust` and accept
the platform's trust prompt.

## Build an OCI layout without pushing

Install the builder into the Python environment used by the AppHost:

```powershell
python -m pip install pycontainer-build==0.7.0
${env:Parameters__registry-endpoint} = 'ghcr.io'
${env:Parameters__registry-repository} = 'example'
dotnet run --project samples\AppHost -- --operation publish --step build --output-path out
```

Inspect `samples\AppHost\obj\pycontainer\api\image\index.json` and the adjacent
generated `pycontainer.toml`. `out` is Aspire's publish output, not the OCI
layout location. This AppHost declares registry parameters, so supply placeholder
values even for an OCI-only build to avoid an interactive parameter prompt.
This command does not push and needs no push credentials; pulling a private
base image can still require credentials.

## Verify the OCI layout offline

After the build, run this from the repository root using pycontainer-build
0.7.0 or later:

```powershell
pycontainer test --config samples\image-tests.json --output samples\AppHost\obj\pycontainer\api\image
```

The checks verify the image's working directory, entrypoint, and application
file. They read the OCI layout without running the image or contacting a
registry. Exit code `0` means all checks passed, `1` means a check failed, and
`2` means the command could not test the image (for example, the layout was
missing or corrupt).

## Push to a remote registry

Use a registry and repository namespace you can write to. For GHCR, authenticate
using a package-write token through a credential provider supported by
pycontainer. Do not put a token in source, command history or the AppHost.

```powershell
${env:Parameters__registry-endpoint} = 'ghcr.io'
${env:Parameters__registry-repository} = '<owner>'
dotnet run --project samples\AppHost -- --operation publish --step push --output-path out
```

The endpoint is a hostname (optionally with a port), not an `https://` URL. The
namespace is separate. Aspire resolves the final image name and tag; read them
from the push task output. A registry-only sample pushes an image, not a deployed
application. See [registry configuration](../docs/configuration.md#registry-and-deployment-configuration)
before using an Aspire-provisioned Azure Container Registry.

### Run the pushed image (optional; requires a container runtime)

Using the exact reference reported by the push:

```powershell
docker run --rm -p 8000:8000 <image-reference> main:app --host 0.0.0.0 --port 8000
```

In another terminal:

```powershell
Invoke-RestMethod http://localhost:8000/
```

The extra arguments matter: the image entrypoint is `python -m uvicorn`.
Aspire normally supplies `main:app` and endpoint arguments during deployment;
a manual `docker run` must supply them itself. A container runtime is needed
only for this optional verification, not to build or push the image.

## Configure the builder

Set the registry parameters from the build or push recipe first, even when
building without pushing. The sample binds the optional `PyContainer` configuration section to
`PyContainerBuildOptions` **only in publish mode**. With no section, all adapter
defaults are preserved. For example, build for ARM64 with a specific base:

```powershell
dotnet run --project samples\AppHost -- --operation publish --step build --output-path out --PyContainer:Platform=linux/arm64 --PyContainer:BaseImage=python:3.12-slim
```

To run a pinned builder through uv without installing pycontainer globally:

```powershell
dotnet run --project samples\AppHost -- --operation publish --step build --output-path out --PyContainer:Command=uv --PyContainer:CommandArguments:0=tool --PyContainer:CommandArguments:1=run --PyContainer:CommandArguments:2=--with --PyContainer:CommandArguments:3=pip --PyContainer:CommandArguments:4=--from --PyContainer:CommandArguments:5=pycontainer-build==0.7.0 --PyContainer:CommandArguments:6=pycontainer
```

The `--with pip` supplies the dependency installer in uv's isolated environment.
If your package index does not mirror pycontainer-build, use an approved index
or replace `pycontainer-build==0.7.0` with
`git+https://github.com/spboyer/pycontainer-build@v0.7.0` in the same command.
For a push, change `--step build` to `--step push` and set the registry
parameters above. See the [API reference](../docs/configuration.md#options) for
all options. `IncludeDependencies=false` is not suitable for this FastAPI app
with a plain Python base: FastAPI and uvicorn must be supplied somehow.

## Validation and cleanup

```powershell
dotnet test tests\PyContainer.Aspire.Hosting.Tests
dotnet build samples\AppHost
```

CI builds this AppHost, exercises a configured `python -m pycontainer.cli` build,
then pushes it to a disposable TLS registry with Docker and
Podman replaced by failing stubs during publish, then runs the image and requires
HTTP 200. It repeats that path with the pinned upstream commit, latest stable
release and current upstream `main`. Docker is used only to host the CI registry
and run the resulting image.

Local run/export can create `samples\api\.venv` and `samples\api\uv.lock`.
The sample lockfile is ignored because resolution can embed local index URLs;
for your own applications, review and commit a lockfile for reproducibility.
Temporary export files under `.pycontainer-aspire` are removed by the adapter.
The generated OCI layout is under the ignored AppHost `obj` directory. Remove
the registry parameter environment variables when finished if reusing the shell:

```powershell
Remove-Item Env:Parameters__registry-endpoint, Env:Parameters__registry-repository -ErrorAction SilentlyContinue
```
