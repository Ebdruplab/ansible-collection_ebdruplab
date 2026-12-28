"""Check an Ansible collection archive without extracting or executing it."""

import hashlib
import json
import re
import tarfile


def inspect_archive(path, expected_digest=None):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected a regular release file at {path}.")
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if expected_digest is not None and digest != expected_digest:
        raise ValueError("The downloaded archive differs from the GitHub release digest.")
    with tarfile.open(path, "r:gz") as archive:
        manifests = [member for member in archive if member.name == "MANIFEST.json"]
        if len(manifests) != 1 or not manifests[0].isfile():
            raise ValueError("Expected one regular MANIFEST.json in the archive.")
        info = json.load(archive.extractfile(manifests[0]))["collection_info"]
    namespace, name, version = info["namespace"], info["name"], info["version"]
    if (
        not all(re.fullmatch(r"[a-z][a-z0-9_]*", part) for part in (namespace, name))
        or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version)
        or path.name != f"{namespace}-{name}-{version}.tar.gz"
    ):
        raise ValueError("The archive manifest disagrees with the selected collection or version.")
    return digest, namespace, name, version
