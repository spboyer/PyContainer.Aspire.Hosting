import base64
import sys
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "eng"))

import pycontainer_dispatch as dispatch  # noqa: E402


CURRENT = "1" * 40
NEW = "2" * 40
TAG_OBJECT = "3" * 40


class FakeApi:
    def __init__(self, responses):
        self.responses = responses

    def get(self, path):
        response = self.responses[path]
        if isinstance(response, Exception):
            raise response
        return response


class PayloadTests(unittest.TestCase):
    def test_rejects_malformed_release_payload_fields(self):
        cases = [
            ("not-a-sha", "v0.4.1", "0.4.1"),
            (NEW, "v0.4.1", "04.1"),
            (NEW, "0.4.1", "0.4.1"),
            (NEW, "v0.4.1", "0.4.2"),
            (NEW, "v0.4.1-rc.01", "0.4.1-rc.01"),
        ]
        for sha, tag, version in cases:
            with self.subTest(sha=sha, tag=tag, version=version):
                with self.assertRaises(dispatch.DispatchError):
                    dispatch.release_target(FakeApi({}), sha, tag, version)

    def test_rejects_updated_payload_without_full_sha(self):
        with self.assertRaises(dispatch.DispatchError):
            dispatch.updated_target("2" * 39)

    def test_rejects_unicode_numerals_in_version_payload(self):
        for version in ("0.4.١", "0.4.1-rc.١"):
            with self.subTest(version=version):
                with self.assertRaises(dispatch.DispatchError):
                    dispatch.release_target(FakeApi({}), NEW, f"v{version}", version)

    def test_rejects_non_string_version_with_dispatch_error(self):
        with self.assertRaises(dispatch.DispatchError):
            dispatch.validate_version(1, "release payload version")

    def test_accepts_strict_release_payload_and_peels_annotated_tag(self):
        tag = "v0.4.1-rc.1+build.7"
        api = FakeApi(
            {
                "repos/spboyer/pycontainer-build/git/ref/tags/v0.4.1-rc.1%2Bbuild.7": {
                    "object": {"type": "tag", "sha": TAG_OBJECT}
                },
                f"repos/spboyer/pycontainer-build/git/tags/{TAG_OBJECT}": {
                    "object": {"type": "commit", "sha": NEW}
                },
            }
        )

        self.assertEqual(
            dispatch.release_target(api, NEW, tag, "0.4.1-rc.1+build.7"),
            NEW,
        )

    def test_rejects_release_sha_tag_commit_mismatch(self):
        api = FakeApi(
            {
                "repos/spboyer/pycontainer-build/git/ref/tags/v0.4.1": {
                    "object": {"type": "commit", "sha": CURRENT}
                }
            }
        )

        with self.assertRaisesRegex(dispatch.DispatchError, "does not match tag"):
            dispatch.release_target(api, NEW, "v0.4.1", "0.4.1")

    def test_surfaces_github_api_errors(self):
        api = FakeApi(
            {
                "repos/spboyer/pycontainer-build/git/ref/tags/v0.4.1":
                dispatch.DispatchError("API unavailable")
            }
        )

        with self.assertRaisesRegex(dispatch.DispatchError, "API unavailable"):
            dispatch.release_target(api, NEW, "v0.4.1", "0.4.1")

    def test_release_target_uses_verified_release_sha_not_latest_main(self):
        main = "5" * 40
        api = FakeApi(
            {
                "repos/spboyer/pycontainer-build/git/ref/tags/v0.4.1": {
                    "object": {"type": "commit", "sha": NEW}
                }
            }
        )

        self.assertEqual(
            dispatch.select_target(
                api,
                "repository_dispatch",
                "pycontainer-released",
                main,
                NEW,
                "v0.4.1",
                "0.4.1",
            ),
            NEW,
        )

    def test_updated_target_preserves_payload_sha_compatibility(self):
        main = "5" * 40

        self.assertEqual(
            dispatch.select_target(
                FakeApi({}),
                "repository_dispatch",
                "pycontainer-updated",
                main,
                NEW,
                "",
                "",
            ),
            NEW,
        )

    def test_release_dispatch_adds_target_validation_leg(self):
        self.assertEqual(
            dispatch.build_matrix("repository_dispatch", NEW, CURRENT),
            ["pinned", "release", "main", "target"],
        )
        self.assertEqual(
            dispatch.build_matrix("workflow_dispatch", NEW, CURRENT),
            ["pinned", "release", "main"],
        )


class ComparisonTests(unittest.TestCase):
    def test_contents_pin_accepts_github_wrapped_base64(self):
        path = (
            "repos/spboyer/PyContainer.Aspire.Hosting/contents/"
            "eng/pycontainer.ref?ref=main"
        )
        encoded = base64.encodebytes(f"{CURRENT}\n".encode()).decode()
        self.assertIn("\n", encoded)

        for wrapped in (encoded, encoded.replace("\n", "\r\n")):
            with self.subTest(line_ending=repr(wrapped[-2:])):
                self.assertEqual(
                    dispatch.contents_pin(
                        FakeApi({path: {"content": wrapped, "encoding": "base64"}}),
                        "spboyer/PyContainer.Aspire.Hosting",
                        "main",
                    ),
                    CURRENT,
                )

    def test_contents_pin_rejects_malformed_base64_response(self):
        path = (
            "repos/spboyer/PyContainer.Aspire.Hosting/contents/"
            "eng/pycontainer.ref?ref=main"
        )

        with self.assertRaisesRegex(dispatch.DispatchError, "malformed"):
            dispatch.contents_pin(
                FakeApi({path: {"content": "not valid base64!", "encoding": "base64"}}),
                "spboyer/PyContainer.Aspire.Hosting",
                "main",
            )

    def test_accepts_only_ahead_status_without_normalizing_other_statuses(self):
        for status in ("ahead", "behind", "diverged", "identical"):
            with self.subTest(status=status):
                path = (
                    f"repos/spboyer/pycontainer-build/compare/{CURRENT}...{NEW}"
                )
                api = FakeApi({path: {"status": status}})
                self.assertEqual(
                    dispatch.compare_commits(
                        api, "spboyer/pycontainer-build", CURRENT, NEW
                    ),
                    status,
                )

    def test_rejects_malformed_compare_response(self):
        path = f"repos/spboyer/pycontainer-build/compare/{CURRENT}...{NEW}"
        with self.assertRaisesRegex(dispatch.DispatchError, "malformed"):
            dispatch.compare_commits(
                FakeApi({path: {}}),
                "spboyer/pycontainer-build",
                CURRENT,
                NEW,
            )

    @patch.object(dispatch.GitHubApi, "get")
    @patch.object(dispatch, "write_outputs")
    @patch.dict(
        dispatch.os.environ,
        {
            "GH_TOKEN": "token",
            "GITHUB_REPOSITORY": "spboyer/PyContainer.Aspire.Hosting",
            "TARGET_SHA": NEW,
        },
        clear=True,
    )
    def test_guard_skips_stale_target_against_reread_main_pin(
        self, write_outputs, api_get
    ):
        contents = (
            "repos/spboyer/PyContainer.Aspire.Hosting/contents/"
            "eng/pycontainer.ref?ref=main"
        )
        comparison = (
            f"repos/spboyer/pycontainer-build/compare/{CURRENT}...{NEW}"
        )
        api_get.side_effect = [
            {"content": base64.b64encode(CURRENT.encode()).decode()},
            {"status": "behind"},
        ]

        dispatch.guard_command()

        self.assertEqual(api_get.call_args_list[0].args[0], contents)
        self.assertEqual(api_get.call_args_list[1].args[0], comparison)
        self.assertEqual(write_outputs.call_args.args[0]["reason"], "main-behind")

    @patch.object(dispatch.GitHubApi, "get")
    @patch.object(dispatch, "write_outputs")
    @patch.dict(
        dispatch.os.environ,
        {
            "GH_TOKEN": "token",
            "GITHUB_REPOSITORY": "spboyer/PyContainer.Aspire.Hosting",
            "TARGET_SHA": NEW,
        },
        clear=True,
    )
    def test_guard_protects_newer_open_bump_pr(
        self, write_outputs, api_get
    ):
        pr_head = "4" * 40
        api_get.side_effect = [
            {"content": base64.b64encode(CURRENT.encode()).decode()},
            {"status": "ahead"},
            [{"head": {"ref": dispatch.BUMP_BRANCH, "sha": pr_head}}],
            {"content": base64.b64encode(NEW.encode()).decode()},
            {"status": "identical"},
        ]

        dispatch.guard_command()

        self.assertEqual(write_outputs.call_args.args[0]["reason"], "pr-identical")
        self.assertFalse(write_outputs.call_args.args[0]["should_bump"] == "true")


class ExactHeadTests(unittest.TestCase):
    @patch.object(dispatch, "read_pin", return_value=NEW)
    @patch.object(dispatch, "resolve_main", return_value="5" * 40)
    @patch.object(dispatch, "latest_release", return_value=("v0.4.1", "0.4.1"))
    @patch.object(dispatch, "verify_pypi")
    @patch.object(dispatch, "write_outputs")
    @patch.dict(
        dispatch.os.environ,
        {
            "EVENT_NAME": "workflow_dispatch",
            "EXPECTED_PR_SHA": "4" * 40,
            "VALIDATION_TARGET_SHA": NEW,
        },
        clear=True,
    )
    def test_validates_recorded_release_pin_after_main_advances(
        self, write_outputs, verify_pypi, latest_release, resolve_main, read_pin
    ):
        dispatch.resolve_command()

        outputs = write_outputs.call_args.args[0]
        self.assertEqual(outputs["pinned"], NEW)
        self.assertEqual(outputs["target"], NEW)
        self.assertEqual(outputs["main"], "5" * 40)

        with patch.dict(dispatch.os.environ, {"VALIDATION_TARGET_SHA": CURRENT}):
            with self.assertRaisesRegex(dispatch.DispatchError, "does not match validation target"):
                dispatch.resolve_command()


class WorkflowTests(unittest.TestCase):
    def test_workflow_wires_both_dispatches_serialized_guard_and_tests(self):
        workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn("types: [pycontainer-updated, pycontainer-released]", workflow)
        self.assertIn("concurrency:", workflow)
        self.assertIn("cancel-in-progress: false", workflow)
        self.assertIn("python eng/pycontainer_dispatch.py resolve", workflow)
        self.assertIn("python eng/pycontainer_dispatch.py guard", workflow)
        self.assertIn("python -m unittest discover -s eng/tests -v", workflow)
        self.assertIn("fromJSON(needs.resolve.outputs.matrix)", workflow)
        self.assertIn("-f pycontainer_sha=\"$SHA\"", workflow)
        self.assertIn("pycontainer-updated", workflow)
        self.assertIn("pycontainer-released", workflow)


if __name__ == "__main__":
    unittest.main()
