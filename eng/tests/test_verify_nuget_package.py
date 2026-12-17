import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from eng.verify_nuget_package import PACKAGE_ID, REPOSITORY_URL, verify_package

DEPENDENCY = '<dependencies><group targetFramework="net8.0"><dependency id="Aspire.Hosting.Python" version="13.6.5" /></group></dependencies>'
LICENSE = '<license type="expression">MIT</license>'


class VerifyNugetPackageTests(unittest.TestCase):
    version = "0.0.4321"
    commit = "a" * 40

    def setUp(self):
        self.directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.readme = self.directory / "README.md"
        self.readme.write_bytes(b"Readme")
        self.build_output = self.directory / "bin"
        self.build_output.mkdir()
        (self.build_output / f"{PACKAGE_ID}.dll").write_bytes(b"assembly")
        (self.build_output / f"{PACKAGE_ID}.xml").write_bytes(b"<doc/>")

    def pack_fixture(self, *, version=None, commit=None, license=LICENSE, dependencies=DEPENDENCY,
                     dll=b"assembly", extra=(), core_properties=("nuget",)):
        path = self.directory / f"{PACKAGE_ID}.{self.version}.nupkg"
        with ZipFile(path, "w") as archive:
            archive.writestr(
                f"{PACKAGE_ID}.nuspec",
                f'<package xmlns="http://schemas.microsoft.com/packaging/2013/05/nuspec.xsd">'
                f"<metadata><id>{PACKAGE_ID}</id><version>{version or self.version}</version>{license}"
                f'<readme>README.md</readme><repository type="git" url="{REPOSITORY_URL}" '
                f'commit="{commit or self.commit}"/>{dependencies}</metadata></package>',
            )
            archive.writestr("_rels/.rels", "<Relationships/>")
            archive.writestr("[Content_Types].xml", "<Types/>")
            for name in core_properties:
                archive.writestr(f"package/services/metadata/core-properties/{name}.psmdcp", "<coreProperties/>")
            archive.writestr("README.md", b"Readme")
            archive.writestr(f"lib/net8.0/{PACKAGE_ID}.dll", dll)
            archive.writestr(f"lib/net8.0/{PACKAGE_ID}.xml", b"<doc/>")
            for name in extra:
                archive.writestr(name, b"x")
        return path

    def verify(self, package):
        verify_package(package, self.version, self.commit, self.readme, self.build_output)

    def test_accepts_package_matching_tag_commit_and_sources(self):
        for core_properties in ("nuget", "ce79b44fe44e4d6ea91b85d8da10b89a"):
            with self.subTest(core_properties=core_properties):
                self.verify(self.pack_fixture(core_properties=(core_properties,)))

    def test_rejects_default_sdk_version_even_when_filename_matches(self):
        with self.assertRaisesRegex(ValueError, "Expected nuspec version"):
            self.verify(self.pack_fixture(version="1.0.0"))

    def test_rejects_metadata_and_content_mismatches(self):
        for options, message in (
            ({"commit": "b" * 40}, "Expected git repository"),
            ({"license": ""}, "Expected license expression MIT"),
            ({"dependencies": ""}, "dependency on Aspire.Hosting.Python"),
            ({"dll": b"substituted"}, "dll does not match its source"),
            ({"extra": ("content/unexpected.txt",)}, "Unexpected package entries"),
            ({"core_properties": ("payload",)}, "Unexpected package entries"),
            ({"extra": ("package/services/metadata/core-properties/nuget.psmdcp\n",)}, "Unexpected package entries"),
            ({"extra": ("package/services/metadata/core-properties/nuget.psmdcp.dll",)}, "Unexpected package entries"),
            ({"core_properties": ("nuget", "ce79b44fe44e4d6ea91b85d8da10b89a")}, "more than one core-properties"),
        ):
            with self.subTest(message=message):
                with self.assertRaisesRegex(ValueError, message):
                    self.verify(self.pack_fixture(**options))
