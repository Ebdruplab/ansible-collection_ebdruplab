"""Resolve a published release from a trusted branch without running code from its tag."""

import os
import re
import subprocess
import sys

from github_release import published_digest


def verify(tag, *, expected_commit=None, expected_digest=None):
    match = re.fullmatch(r"(?:([a-z][a-z0-9_]*)\.([a-z][a-z0-9_]*)-)?v([0-9]+\.[0-9]+\.[0-9]+)", tag)
    if not match:
        raise ValueError("Supply a release tag such as v5.2.0 or ebdruplab.automation-v2.0.1.")
    namespace, name, version = match.groups()
    if not namespace:
        namespace, name = "ebdruplab", "semaphoreui"
    archive = f"{namespace}-{name}-{version}.tar.gz"

    commit = subprocess.check_output(
        ["git", "rev-parse", "--verify", f"refs/tags/{tag}^{{commit}}"], text=True
    ).strip()
    if expected_commit is not None and commit != expected_commit:
        raise ValueError("The tag differs from the release commit.")
    if subprocess.run(["git", "merge-base", "--is-ancestor", commit, "HEAD"]).returncode:
        raise ValueError("The release commit is not part of the selected branch.")
    digest = published_digest(tag, commit, archive)
    if not digest or (expected_digest is not None and digest != expected_digest):
        raise ValueError("Missing or mismatched GitHub release digest.")
    return archive, digest


if __name__ == "__main__":
    tag = os.environ["TAG"]
    try:
        # Manual retries resolve the existing tag. Automatic runs must also
        # match the original build, even if the release has since been edited.
        if os.environ["GITHUB_EVENT_NAME"] == "repository_dispatch":
            archive, digest = verify(
                tag, expected_commit=os.environ["EXPECTED_COMMIT"], expected_digest=os.environ["EXPECTED_DIGEST"]
            )
        else:
            archive, digest = verify(tag)
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            print(f"tag={tag}\narchive={archive}\nsha256={digest}", file=output)
    except (ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Could not verify the Galaxy release: {exc}")
