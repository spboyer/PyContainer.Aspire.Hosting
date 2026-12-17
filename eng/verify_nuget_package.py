import argparse
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile

PACKAGE_ID = "PyContainer.Aspire.Hosting"
REPOSITORY_URL = "https://github.com/spboyer/PyContainer.Aspire.Hosting"
LICENSE_EXPRESSION = "MIT"
TARGET_FRAMEWORK = "net8.0"
REQUIRED_DEPENDENCY = "Aspire.Hosting.Python"
REPO_ROOT = Path(__file__).resolve().parent.parent
LIBRARY_FILES = (f"{PACKAGE_ID}.dll", f"{PACKAGE_ID}.xml")
# Older NuGet names core properties with a random hex ID; newer NuGet (SDK 10.0.4xx) uses nuget.psmdcp.
CORE_PROPERTIES = re.compile(r"package/services/metadata/core-properties/([0-9a-f]{32}|nuget)\.psmdcp")
PACKAGING_METADATA = re.compile(rf"_rels/\.rels|\[Content_Types\]\.xml|{CORE_PROPERTIES.pattern}")


def verify_package(package: Path, version: str, commit: str, readme: Path, build_output: Path) -> None:
    expected_name = f"{PACKAGE_ID}.{version}.nupkg"
    if package.name != expected_name:
        raise ValueError(f"Expected {expected_name}, got {package.name}")

    expected_payload = {"README.md": readme.read_bytes()}
    for name in LIBRARY_FILES:
        expected_payload[f"lib/{TARGET_FRAMEWORK}/{name}"] = (build_output / name).read_bytes()

    with ZipFile(package) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError("Package contains duplicate entries")
        nuspec = f"{PACKAGE_ID}.nuspec"
        unexpected = sorted(
            name for name in names
            if name != nuspec and name not in expected_payload and not PACKAGING_METADATA.fullmatch(name)
        )
        if unexpected:
            raise ValueError(f"Unexpected package entries: {unexpected}")
        if sum(1 for name in names if CORE_PROPERTIES.fullmatch(name)) > 1:
            raise ValueError("Package contains more than one core-properties entry")
        for member, expected in expected_payload.items():
            if member not in names:
                raise ValueError(f"Package entry {member} is missing")
            if archive.read(member) != expected:
                raise ValueError(f"Package entry {member} does not match its source")
        corrupt_member = archive.testzip()
        if corrupt_member is not None:
            raise ValueError(f"Package entry {corrupt_member} is corrupt")

        metadata = ET.fromstring(archive.read(nuspec)).find("{*}metadata")
        if metadata is None:
            raise ValueError("Package has no nuspec metadata")
        for field, expected in {"id": PACKAGE_ID, "version": version, "readme": "README.md"}.items():
            actual = metadata.findtext(f"{{*}}{field}")
            if actual != expected:
                raise ValueError(f"Expected nuspec {field} {expected!r}, got {actual!r}")
        license_element = metadata.find("{*}license")
        if license_element is None or license_element.get("type") != "expression" or license_element.text != LICENSE_EXPRESSION:
            raise ValueError(f"Expected license expression {LICENSE_EXPRESSION}")
        repository = metadata.find("{*}repository")
        if repository is None or any(
            repository.get(key) != value
            for key, value in {"url": REPOSITORY_URL, "type": "git", "commit": commit}.items()
        ):
            raise ValueError(f"Expected git repository {REPOSITORY_URL} at {commit}")
        groups = metadata.findall("{*}dependencies/{*}group")
        if [group.get("targetFramework") for group in groups] != [TARGET_FRAMEWORK] or not any(
            dependency.get("id") == REQUIRED_DEPENDENCY and dependency.get("version")
            for dependency in groups[0].findall("{*}dependency")
        ):
            raise ValueError(f"Expected a {TARGET_FRAMEWORK} dependency on {REQUIRED_DEPENDENCY}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Verify the packed NuGet release artifact.")
    parser.add_argument("package", type=Path)
    parser.add_argument("version")
    parser.add_argument("commit")
    parser.add_argument("--readme", type=Path, default=REPO_ROOT / "README.md")
    parser.add_argument(
        "--build-output",
        type=Path,
        default=REPO_ROOT / "src" / PACKAGE_ID / "bin" / "Release" / TARGET_FRAMEWORK,
    )
    args = parser.parse_args()
    verify_package(args.package, args.version, args.commit, args.readme, args.build_output)
