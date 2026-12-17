# Releasing to NuGet.org

## One-time setup

1. A GitHub repository admin creates the `nuget` environment. Under
   **Deployment branches and tags**, choose **Selected branches and tags**.
   Add a **Tag** rule with pattern `v*.*.*`; add no branch rules. Restrict
   creation, updates, and deletion of matching release tags to release
   maintainers with a tag ruleset. The workflow additionally checks for
   exactly `vMAJOR.MINOR.PATCH`, without leading zeroes, suffixes, or build
   metadata.
2. The intended NuGet.org package owner (or a member authorized for the
   owning organization) adds a
   [Trusted Publishing policy](https://learn.microsoft.com/nuget/nuget-org/trusted-publishing):

   | Field | Value |
   | --- | --- |
   | Repository Owner | `spboyer` |
   | Repository | `PyContainer.Aspire.Hosting` |
   | Workflow File | `release.yml` |
   | Environment | `nuget` |
   | Scope | **Push new packages and package versions** |
   | Glob Patterns and Packages | `PyContainer.Aspire.Hosting` (exact ID, no wildcard) |

   After the first publish, the owner can narrow the scope to **Push only new
   package versions**. No unlist, stage, or all-packages access is needed.
3. A GitHub repository admin sets the `NUGET_USER` configuration variable
   **in the `nuget` environment** to the NuGet.org profile name of the user who
   created the Trusted Publishing policy, not their email, GitHub username,
   or the owning organization's name. Do not store a NuGet API key; the
   workflow obtains a short-lived key via OIDC.

The package includes this repository's URL, the source commit, and the
README. The repository does not currently declare a license; the package
does not claim one. Resolve any licensing decision with the repository owner
before the first public release.

## Release a version

Choose the Hosting package version independently of the upstream Python
package. Wait for `ci` to pass on the exact commit pushed to `main`, including
the pycontainer compatibility matrix. Once setup is complete, create and
push an annotated `vMAJOR.MINOR.PATCH` tag pointing at that commit. Never move
or reuse a release tag.

The workflow tests and packs that commit, checks the package ID, version,
metadata and library contents, and passes the same `.nupkg` to both publishing
jobs. The GitHub Release is created only after NuGet.org accepts the upload;
NuGet indexing can take additional time.

## Recover a failed release

- If validation fails, fix the problem before publishing. Do not retag a
  different commit with the same version.
- If the NuGet push failed or its outcome is unclear, check NuGet.org and
  the workflow log before retrying. A duplicate version is not treated as
  success. If NuGet accepted the package but the job did not record success,
  verify the version and provenance against the workflow artifact before
  manually creating or completing the GitHub Release with that artifact.
- If only the GitHub Release job failed after a successful push, rerun
  **failed jobs**, not the entire workflow. The job can resume a draft it
  created in the same workflow run. It verifies the asset byte for byte before
  publishing the draft or accepting an already published release. If another
  draft or a mismatched asset exists, inspect the release manually using the
  original workflow artifact. Never overwrite a different asset.
