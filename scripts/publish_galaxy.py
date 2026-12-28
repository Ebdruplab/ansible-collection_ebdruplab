"""Publish only the verified GitHub release. A failed job is safe to rerun."""

import json
import os
import re
import subprocess
import sys
import tempfile
import time
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

from release_archive import inspect_archive

GALAXY = "https://galaxy.ansible.com"
AUTH_ERROR = "Galaxy denied access. Check the galaxy environment's GALAXY_TOKEN and namespace permissions."
RETRY = "The GitHub release is intact. Re-run failed jobs after correcting the problem."


def is_published(url, digest, *, wait=False):
    """Retry reads, including a short delay for the index to catch up with an import."""
    for delay in (0, 5, 15, 30):
        if delay:
            time.sleep(delay)
        try:
            with urlopen(url, timeout=15) as response:
                remote = json.load(response)["artifact"]["sha256"]
        except HTTPError as exc:
            with exc:
                if exc.code == 404:
                    if wait:
                        continue
                    return False
                if exc.code in (401, 403):
                    raise ValueError(AUTH_ERROR) from None
                if exc.code not in (408, 429) and exc.code < 500:
                    raise ValueError(f"Galaxy version lookup failed with HTTP {exc.code}.") from None
                print(f"Galaxy version lookup returned HTTP {exc.code}.")
        except (OSError, HTTPException):
            print("Galaxy version lookup timed out or the connection failed.")
        except (ValueError, KeyError, TypeError):
            raise ValueError("Galaxy returned invalid version metadata.") from None
        else:
            if remote != digest:
                raise ValueError("Galaxy already has different bytes for this version. Use a new version.")
            print("Galaxy has the exact GitHub archive. SHA-256 verified.")
            return True
    raise ValueError("Could not confirm the version on Galaxy. Check service and import status.")


def upload(path, token):
    # Use a clean working directory and configuration. Keep the token out of
    # arguments, pip, the checkout, and any error text supplied by a server.
    with tempfile.TemporaryDirectory() as work:
        env = {
            "PATH": os.environ["PATH"],
            "HOME": work,
            "LANG": "C.UTF-8",
            "ANSIBLE_GALAXY_SERVER_LIST": "galaxy",
            "ANSIBLE_GALAXY_SERVER_GALAXY_URL": GALAXY + "/",
            "ANSIBLE_GALAXY_SERVER_GALAXY_TOKEN": token,
        }
        try:
            result = subprocess.run(
                [
                    "ansible-galaxy",
                    "collection",
                    "publish",
                    str(path.resolve()),
                    "--server",
                    "galaxy",
                    "--timeout",
                    "30",
                    "--import-timeout",
                    "240",
                ],
                check=False,
                cwd=work,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=420,
            )
        except subprocess.TimeoutExpired:
            print("Galaxy import timed out. Checking whether the upload succeeded.")
            return
    if result.returncode:
        # Never relay CLI output. It can contain server-controlled text.
        match = re.search(rb"HTTP (?:Code: |Error )([0-9]{3})\b", result.stdout)
        code = int(match[1]) if match else None
        if code in (401, 403) or b"Unauthorized" in result.stdout or b"Forbidden" in result.stdout:
            raise ValueError(AUTH_ERROR)
        reason = f"HTTP {code}" if code else "upload or import failed"
        print(f"Galaxy reported {reason}. Checking for an accepted upload before failing.")


def publish(path, expected_digest, token):
    digest, namespace, name, version = inspect_archive(path, expected_digest)
    url = (
        f"{GALAXY}/api/v3/plugin/ansible/content/published/collections/index/"
        f"{namespace}/{name}/versions/{version}/"
    )
    if is_published(url, digest):
        return
    if not token.strip():
        raise ValueError("Missing GALAXY_TOKEN. Set it in the galaxy GitHub environment.")
    upload(path, token.strip())
    # An interrupted POST may already have queued an import. Do not blindly resubmit.
    is_published(url, digest, wait=True)


if __name__ == "__main__":
    try:
        publish(Path(sys.argv[1]), sys.argv[2], os.environ.pop("GALAXY_TOKEN", ""))
    except (ValueError, KeyError, OSError) as exc:
        sys.exit(f"Galaxy publication failed: {exc} {RETRY}")
