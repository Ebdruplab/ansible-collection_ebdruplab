"""Create a GitHub release once. Never move a tag or overwrite a published file."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

from release_archive import inspect_archive


def gh_api(endpoint):
    return json.loads(subprocess.check_output(["gh", "api", "repos/{owner}/{repo}/" + endpoint]))


def published_digest(tag, sha, filename):
    refs = gh_api(f"git/matching-refs/tags/{tag}")
    ref = next((r for r in refs if r["ref"] == f"refs/tags/{tag}"), None)
    if ref is None:
        return None
    target = ref["object"]
    if target["type"] == "tag":
        target = gh_api(f"git/tags/{target['sha']}")["object"]
    if target["type"] != "commit" or target["sha"] != sha:
        raise ValueError(f"Tag {tag} already exists and does not point to {sha}.")
    # Fail closed if a bare tag, draft or incomplete release needs operator attention.
    release = gh_api(f"releases/tags/{tag}")
    assets = [a for a in release["assets"] if a["name"] == filename and a["state"] == "uploaded"]
    if release["draft"] or release["tag_name"] != tag or len(assets) != 1:
        raise ValueError(f"Expected one published {filename} on release {tag}. Check the GitHub release.")
    digest = assets[0].get("digest") or ""
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", digest) or digest not in (release["body"] or ""):
        raise ValueError(f"The GitHub digest for {filename} is missing or differs from the release notes.")
    return digest.removeprefix("sha256:")


def publish(tag, sha, path, collection):
    digest = published_digest(tag, sha, path.name)
    if digest:
        print(f"Reusing the published {path.name} at {tag}.")
        return digest
    digest, namespace, name, version = inspect_archive(path)
    if collection != f"{namespace}.{name}":
        raise ValueError("Built a different collection than the pull request selected.")
    # GitHub CLI stages the asset in a draft before publishing and creating the tag.
    subprocess.run(
        [
            "gh",
            "release",
            "create",
            tag,
            str(path),
            "--target",
            sha,
            "--title",
            f"{collection} {version}",
            "--notes",
            f"Ansible collection {collection} {version} from {sha}.\n\n{path.name}\nsha256:{digest}",
        ],
        check=True,
    )
    if published_digest(tag, sha, path.name) != digest:
        raise ValueError("GitHub release verification failed. Check the tag and archive before retrying.")
    return digest


if __name__ == "__main__":
    tag = os.environ["TAG"]
    sha = os.environ["RELEASE_SHA"]
    archive = Path("dist") / os.environ["ARCHIVE"]
    try:
        if sys.argv[1] == "check":
            exists = published_digest(tag, sha, archive.name) is not None
            output = f"published={str(exists).lower()}"
        elif sys.argv[1] == "release":
            output = f"sha256={publish(tag, sha, archive, os.environ['COLLECTION'])}"
        else:
            sys.exit("Use check or release.")
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as outputs:
            print(output, file=outputs)
    except ValueError as exc:
        sys.exit(f"GitHub release failed: {exc}")
