import argparse
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile

PACKAGE_ID = "PyContainer.Aspire.Hosting"
REPOSITORY_URL = "https://github.com/spboyer/PyContainer.Aspire.Hosting"


def verify_package(package: Path, version: str, commit: str) -> None:
    expected_name = f"{PACKAGE_ID}.{version}.nupkg"
    if package.name != expected_name:
        raise ValueError(f"Expected {expected_name}, got {package.name}")

    with ZipFile(package) as archive:
        metadata = ET.fromstring(archive.read(f"{PACKAGE_ID}.nuspec")).find("{*}metadata")
        if metadata is None:
            raise ValueError("Package has no nuspec metadata")
        for field, expected in {"id": PACKAGE_ID, "version": version, "readme": "README.md"}.items():
            actual = metadata.findtext(f"{{*}}{field}")
            if actual != expected:
                raise ValueError(f"Expected nuspec {field} {expected!r}, got {actual!r}")
        repository = metadata.find("{*}repository")
        if repository is None or any(
            repository.get(key) != value
            for key, value in {"url": REPOSITORY_URL, "type": "git", "commit": commit}.items()
        ):
            raise ValueError(f"Expected git repository {REPOSITORY_URL} at {commit}")
        for member in ("README.md", f"lib/net8.0/{PACKAGE_ID}.dll", f"lib/net8.0/{PACKAGE_ID}.xml"):
            if archive.getinfo(member).file_size == 0:
                raise ValueError(f"Package entry {member} is empty")
        corrupt_member = archive.testzip()
        if corrupt_member is not None:
            raise ValueError(f"Package entry {corrupt_member} is corrupt")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Verify the packed NuGet release artifact.")
    parser.add_argument("package", type=Path)
    parser.add_argument("version")
    parser.add_argument("commit")
    args = parser.parse_args()
    verify_package(args.package, args.version, args.commit)
