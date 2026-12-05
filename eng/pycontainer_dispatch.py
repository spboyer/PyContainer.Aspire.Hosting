#!/usr/bin/env python3

import base64
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


UPSTREAM_REPOSITORY = "spboyer/pycontainer-build"
BUMP_BRANCH = "chore/bump-pycontainer"
PIN_PATH = "eng/pycontainer.ref"
SHA_PATTERN = re.compile(r"^[0-9a-f]{40}$")


class DispatchError(Exception):
    pass


class GitHubApi:
    def __init__(self, token: str, opener: Callable[..., Any] = urlopen) -> None:
        self._token = token
        self._opener = opener

    def get(self, path: str) -> Any:
        url = f"https://api.github.com/{path.lstrip('/')}"
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "PyContainer-Aspire-Hosting-CI",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        request = Request(url, headers=headers)
        try:
            with self._opener(request, timeout=30) as response:
                return json.load(response)
        except HTTPError as error:
            details = error.read().decode("utf-8", errors="replace")
            raise DispatchError(
                f"GitHub API GET {path} failed with HTTP {error.code}: {details[:500]}"
            ) from error
        except URLError as error:
            raise DispatchError(f"GitHub API GET {path} failed: {error.reason}") from error
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise DispatchError(f"GitHub API GET {path} returned invalid JSON") from error


def get_json(url: str) -> Any:
    request = Request(url, headers={"User-Agent": "PyContainer-Aspire-Hosting-CI"})
    try:
        with urlopen(request, timeout=30) as response:
            return json.load(response)
    except HTTPError as error:
        raise DispatchError(f"GET {url} failed with HTTP {error.code}") from error
    except URLError as error:
        raise DispatchError(f"GET {url} failed: {error.reason}") from error
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise DispatchError(f"GET {url} returned invalid JSON") from error


def validate_sha(value: str, name: str) -> str:
    if not isinstance(value, str) or not SHA_PATTERN.fullmatch(value):
        raise DispatchError(f"{name} must be exactly 40 lowercase hexadecimal characters")
    return value


def validate_version(value: str, name: str) -> str:
    if not isinstance(value, str):
        raise DispatchError(f"{name} is not a strict SemVer-like version: {value!r}")

    version, separator, build = value.partition("+")
    if separator and (not build or not all(valid_identifier(part) for part in build.split("."))):
        raise DispatchError(f"{name} is not a strict SemVer-like version: {value!r}")

    core, separator, prerelease = version.partition("-")
    if separator and (
        not prerelease
        or not all(valid_identifier(part) for part in prerelease.split("."))
        or any(is_ascii_digits(part) and has_leading_zero(part) for part in prerelease.split("."))
    ):
        raise DispatchError(f"{name} is not a strict SemVer-like version: {value!r}")

    parts = core.split(".")
    if len(parts) != 3 or not all(is_ascii_digits(part) and not has_leading_zero(part) for part in parts):
        raise DispatchError(f"{name} is not a strict SemVer-like version: {value!r}")
    return value


def is_ascii_digits(value: str) -> bool:
    return bool(value) and all("0" <= character <= "9" for character in value)


def valid_identifier(value: str) -> bool:
    return bool(value) and bool(re.fullmatch(r"[0-9A-Za-z-]+", value))


def has_leading_zero(value: str) -> bool:
    return len(value) > 1 and value.startswith("0")


def resolve_tag_commit(api: GitHubApi, repository: str, tag: str) -> str:
    if not tag or any(character.isspace() for character in tag):
        raise DispatchError("release tag is missing or contains whitespace")

    encoded_tag = quote(tag, safe="")
    ref = api.get(f"repos/{repository}/git/ref/tags/{encoded_tag}")
    try:
        object_type = ref["object"]["type"]
        object_sha = validate_sha(ref["object"]["sha"], "tag object SHA")
    except (KeyError, TypeError) as error:
        raise DispatchError(f"GitHub tag response for {tag!r} is malformed") from error

    visited: set[str] = set()
    while object_type == "tag":
        if object_sha in visited:
            raise DispatchError(f"annotated tag {tag!r} contains a tag cycle")
        visited.add(object_sha)
        tag_object = api.get(f"repos/{repository}/git/tags/{object_sha}")
        try:
            object_type = tag_object["object"]["type"]
            object_sha = validate_sha(tag_object["object"]["sha"], "annotated tag target SHA")
        except (KeyError, TypeError) as error:
            raise DispatchError(f"GitHub tag object response for {tag!r} is malformed") from error

    if object_type != "commit":
        raise DispatchError(f"tag {tag!r} resolves to unsupported object type {object_type!r}")
    return object_sha


def release_target(api: GitHubApi, payload_sha: str, tag: str, version: str) -> str:
    payload_sha = validate_sha(payload_sha, "release payload SHA")
    version = validate_version(version, "release payload version")
    if tag != f"v{version}":
        raise DispatchError(f"release payload tag {tag!r} does not match version {version!r}")
    tag_sha = resolve_tag_commit(api, UPSTREAM_REPOSITORY, tag)
    if payload_sha != tag_sha:
        raise DispatchError(
            f"release payload SHA {payload_sha} does not match tag {tag!r} commit {tag_sha}"
        )
    return payload_sha


def updated_target(payload_sha: str) -> str:
    return validate_sha(payload_sha, "updated payload SHA")


def resolve_main(api: GitHubApi) -> str:
    ref = api.get(f"repos/{UPSTREAM_REPOSITORY}/git/ref/heads/main")
    try:
        return validate_sha(ref["object"]["sha"], "upstream main SHA")
    except (KeyError, TypeError) as error:
        raise DispatchError("GitHub main-ref response is malformed") from error


def select_target(
    api: GitHubApi,
    event_name: str,
    event_action: str,
    main: str,
    payload_sha: str,
    payload_tag: str,
    payload_version: str,
) -> str:
    if event_name == "repository_dispatch" and event_action == "pycontainer-released":
        return release_target(api, payload_sha, payload_tag, payload_version)
    if event_name == "repository_dispatch" and event_action == "pycontainer-updated":
        return updated_target(payload_sha)
    return main


def build_matrix(event_name: str, target: str, main: str) -> list[str]:
    matrix = ["pinned", "release", "main"]
    if event_name == "repository_dispatch" and target != main:
        matrix.append("target")
    return matrix


def latest_release(api: GitHubApi) -> tuple[str, str]:
    release = api.get(f"repos/{UPSTREAM_REPOSITORY}/releases/latest")
    try:
        if release["prerelease"] is not False:
            raise DispatchError("latest GitHub release is a prerelease")
        tag = release["tag_name"]
    except (KeyError, TypeError) as error:
        raise DispatchError("GitHub latest-release response is malformed") from error
    if not isinstance(tag, str) or not tag.startswith("v"):
        raise DispatchError(f"unsupported latest release tag: {tag!r}")
    return tag, validate_version(tag[1:], "latest release version")


def verify_pypi(version: str, fetch: Callable[[str], Any] = get_json) -> None:
    data = fetch(f"https://pypi.org/pypi/pycontainer-build/{quote(version, safe='')}/json")
    try:
        files = data["urls"]
        if not isinstance(files, list):
            raise TypeError("urls is not a list")
        available = (
            data["info"]["version"] == version
            and bool(files)
            and all(isinstance(file, dict) for file in files)
            and any(file.get("yanked") is not True for file in files)
        )
    except (AttributeError, KeyError, TypeError) as error:
        raise DispatchError("PyPI release response is malformed") from error
    if not available:
        raise DispatchError(f"PyPI release {version} is missing or yanked")


def compare_commits(api: GitHubApi, repository: str, current: str, target: str) -> str:
    current = validate_sha(current, "current pin")
    target = validate_sha(target, "target SHA")
    comparison = api.get(
        f"repos/{repository}/compare/{quote(current, safe='')}...{quote(target, safe='')}"
    )
    try:
        status = comparison["status"]
        if not isinstance(status, str):
            raise TypeError("status is not a string")
    except (KeyError, TypeError) as error:
        raise DispatchError("GitHub compare response is malformed") from error
    if status not in {"ahead", "behind", "diverged", "identical"}:
        raise DispatchError(f"GitHub compare returned unsupported status {status!r}")
    return status


def read_pin(path: Path) -> str:
    try:
        value = path.read_text(encoding="utf-8").strip()
    except OSError as error:
        raise DispatchError(f"unable to read pin file {path}: {error}") from error
    return validate_sha(value, "current pin")


def write_outputs(outputs: dict[str, str]) -> None:
    output_path = os.environ.get("GITHUB_OUTPUT")
    if not output_path:
        for key, value in outputs.items():
            print(f"{key}={value}")
        return
    with open(output_path, "a", encoding="utf-8") as stream:
        for key, value in outputs.items():
            stream.write(f"{key}={value}\n")


def resolve_command() -> None:
    api = GitHubApi(os.environ.get("GH_TOKEN", ""))
    pinned = read_pin(Path(PIN_PATH))
    main = resolve_main(api)
    _, release = latest_release(api)
    verify_pypi(release)

    event_name = os.environ.get("EVENT_NAME", "")
    event_action = os.environ.get("EVENT_ACTION", "")
    target = select_target(
        api,
        event_name,
        event_action,
        main,
        os.environ.get("DISPATCH_SHA", ""),
        os.environ.get("DISPATCH_TAG", ""),
        os.environ.get("DISPATCH_VERSION", ""),
    )

    expected_pr_sha = os.environ.get("EXPECTED_PR_SHA", "")
    if expected_pr_sha:
        target = validate_sha(
            os.environ.get("VALIDATION_TARGET_SHA", ""),
            "exact-head validation target SHA",
        )
        if pinned != target:
            raise DispatchError(
                f"bump PR pin {pinned} does not match validation target {target}"
            )

    write_outputs(
        {
            "pinned": pinned,
            "main": main,
            "release": release,
            "target": target,
            "matrix": json.dumps(
                build_matrix(event_name, target, main), separators=(",", ":")
            ),
        }
    )


def contents_pin(api: GitHubApi, repository: str, ref: str) -> str:
    encoded_ref = quote(ref, safe="")
    response = api.get(f"repos/{repository}/contents/{PIN_PATH}?ref={encoded_ref}")
    try:
        encoded_content = response["content"]
        if not isinstance(encoded_content, str):
            raise TypeError("content is not a string")
        normalized_content = encoded_content.replace("\r", "").replace("\n", "")
        content = base64.b64decode(normalized_content, validate=True).decode("utf-8")
    except (KeyError, TypeError, ValueError, UnicodeDecodeError) as error:
        raise DispatchError(f"GitHub contents response for {PIN_PATH} at {ref} is malformed") from error
    return validate_sha(content.strip(), f"pin at {ref}")


def guard_command() -> None:
    token = os.environ.get("GH_TOKEN", "")
    repository = os.environ.get("GITHUB_REPOSITORY", "")
    if "/" not in repository:
        raise DispatchError("GITHUB_REPOSITORY is missing or malformed")
    target = validate_sha(os.environ.get("TARGET_SHA", ""), "bump target SHA")
    api = GitHubApi(token)
    main_pin = contents_pin(api, repository, "main")
    main_status = compare_commits(api, UPSTREAM_REPOSITORY, main_pin, target)
    if main_status != "ahead":
        print(
            f"Skipping bump: target {target} is {main_status} relative to current main pin {main_pin}."
        )
        write_outputs(
            {
                "should_bump": "false",
                "main_pin": main_pin,
                "pr_pin": "",
                "reason": f"main-{main_status}",
            }
        )
        return

    owner = repository.split("/", 1)[0]
    pulls = api.get(
        f"repos/{repository}/pulls?state=open&head={quote(owner + ':' + BUMP_BRANCH, safe=':%')}&per_page=100"
    )
    if not isinstance(pulls, list):
        raise DispatchError("GitHub open-pulls response is malformed")
    if not all(isinstance(pull, dict) for pull in pulls):
        raise DispatchError("GitHub open-pulls response contains malformed items")
    matching = [pull for pull in pulls if pull.get("head", {}).get("ref") == BUMP_BRANCH]
    if len(matching) > 1:
        raise DispatchError(f"more than one open pull request targets {BUMP_BRANCH}")

    pr_pin = ""
    if matching:
        try:
            head_sha = matching[0]["head"]["sha"]
        except (KeyError, TypeError) as error:
            raise DispatchError("GitHub open-pull response is malformed") from error
        pr_pin = contents_pin(api, repository, head_sha)
        pr_status = compare_commits(api, UPSTREAM_REPOSITORY, pr_pin, target)
        if pr_status != "ahead":
            print(
                f"Skipping bump: target {target} is {pr_status} relative to existing "
                f"open bump PR pin {pr_pin}."
            )
            write_outputs(
                {
                    "should_bump": "false",
                    "main_pin": main_pin,
                    "pr_pin": pr_pin,
                    "reason": f"pr-{pr_status}",
                }
            )
            return

    write_outputs(
        {
            "should_bump": "true",
            "main_pin": main_pin,
            "pr_pin": pr_pin,
            "reason": "ahead",
        }
    )


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in {"resolve", "guard"}:
        print("usage: pycontainer_dispatch.py <resolve|guard>", file=sys.stderr)
        return 2
    try:
        resolve_command() if sys.argv[1] == "resolve" else guard_command()
    except DispatchError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
