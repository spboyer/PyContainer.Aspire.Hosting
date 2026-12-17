import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from eng.verify_nuget_package import PACKAGE_ID, REPOSITORY_URL, verify_package


class VerifyNugetPackageTests(unittest.TestCase):
    version = "0.0.4321"
    commit = "a" * 40

    def pack_fixture(self, directory, *, version=None, commit=None, dll=b"assembly"):
        path = Path(directory) / f"{PACKAGE_ID}.{self.version}.nupkg"
        with ZipFile(path, "w") as archive:
            archive.writestr(
                f"{PACKAGE_ID}.nuspec",
                f'<package xmlns="http://schemas.microsoft.com/packaging/2013/05/nuspec.xsd">'
                f"<metadata><id>{PACKAGE_ID}</id><version>{version or self.version}</version>"
                f'<readme>README.md</readme><repository type="git" url="{REPOSITORY_URL}" '
                f'commit="{commit or self.commit}"/></metadata></package>',
            )
            archive.writestr("README.md", "Readme")
            archive.writestr(f"lib/net8.0/{PACKAGE_ID}.dll", dll)
            archive.writestr(f"lib/net8.0/{PACKAGE_ID}.xml", "<doc/>")
        return path

    def test_accepts_package_matching_tag_and_commit(self):
        with tempfile.TemporaryDirectory() as directory:
            verify_package(self.pack_fixture(directory), self.version, self.commit)

    def test_rejects_default_sdk_version_even_when_filename_matches(self):
        with tempfile.TemporaryDirectory() as directory:
            package = self.pack_fixture(directory, version="1.0.0")
            with self.assertRaisesRegex(ValueError, "Expected nuspec version"):
                verify_package(package, self.version, self.commit)

    def test_rejects_wrong_source_commit_and_empty_library(self):
        with tempfile.TemporaryDirectory() as directory:
            for options, message in (
                ({"commit": "b" * 40}, "Expected git repository"),
                ({"dll": b""}, "Package entry .*dll is empty"),
            ):
                with self.subTest(message=message):
                    with self.assertRaisesRegex(ValueError, message):
                        verify_package(self.pack_fixture(directory, **options), self.version, self.commit)
