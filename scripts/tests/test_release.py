"""Offline release checks. No GitHub writes or Galaxy credentials required."""

import hashlib
import io
import json
import subprocess
import sys
import tarfile
import tempfile
import unittest
from contextlib import chdir, redirect_stdout
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import check_collection as check
import github_release as github
import publish_galaxy as galaxy
import verify_galaxy_release as verify_galaxy
from release_archive import inspect_archive


class PullRequestTest(unittest.TestCase):
    def test_select_collection(self):
        path = "ansible_collections/ebdruplab/automation"
        changes = ["README.md", f"{path}/galaxy.yml", f"{path}/plugins/callback/http_event.py"]
        self.assertEqual(check.select_collection(changes), Path(path))
        with self.assertRaises(ValueError):
            check.select_collection(["README.md"])
        with self.assertRaises(ValueError):
            check.select_collection(changes + ["ansible_collections/ebdruplab/semaphoreui/README.md"])

    def test_branch_and_version(self):
        for branch in ("release/5.0.1", "release/v5.0.1", "bug/5.0.1", "bugfix/30-project-create"):
            check.validate_version(branch, "5.0.1", "5.0.0")
        for branch in ("feature/5.0.1", "release/5.0.2", "release/5.0", "release/latest", "bug/fix-v5.0.2"):
            with self.subTest(branch=branch), self.assertRaises(ValueError):
                check.validate_version(branch, "5.0.1", "5.0.0")
        for version in ("5.0.01", "5.0.0", "4.9.9", "5.0.1\nextra", 5):
            with self.subTest(version=version), self.assertRaises(ValueError):
                check.validate_version("bug/ticket", version, "5.0.0")
        check.validate_version("bug/ticket", "5.10.0", "5.9.9")

    def test_git_diff_and_collection_identity(self):
        def commit():
            subprocess.run(["git", "add", "."], check=True)
            subprocess.run(
                [
                    "git",
                    "-c",
                    "user.name=Tests",
                    "-c",
                    "user.email=tests@example.org",
                    "commit",
                    "--no-gpg-sign",
                    "-qm",
                    "test",
                ],
                check=True,
            )

        with tempfile.TemporaryDirectory() as work, chdir(work):
            subprocess.run(["git", "init", "-q"], check=True)
            meta = Path("ansible_collections/ebdruplab/automation/galaxy.yml")
            meta.parent.mkdir(parents=True)
            data = "namespace: ebdruplab\nname: automation\nversion: 2.0.0\n"
            meta.write_text(data)
            commit()
            meta.write_text(data.replace("2.0.0", "2.0.1"))
            commit()
            root, release = check.identify("HEAD~1", "release/2.0.1")
            self.assertEqual(root, meta.parent)
            self.assertEqual(release["tag"], "ebdruplab.automation-v2.0.1")
            self.assertEqual(release["archive"], "ebdruplab-automation-2.0.1.tar.gz")
            meta.write_text(data.replace("automation", "semaphoreui"))
            commit()
            with self.assertRaisesRegex(ValueError, "namespace or name"):
                check.identify("HEAD~1", "release/2.0.0")

    def test_missing_docs_fail_even_if_ansible_doc_exits_zero(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work) / "ansible_collections/org/collection"
            folder = root / "plugins/modules"
            folder.mkdir(parents=True)
            module = folder / "example.py"
            module.touch()
            with (
                patch.object(subprocess, "check_output", return_value=b"{}"),
                self.assertRaisesRegex(ValueError, "DOCUMENTATION"),
            ):
                check.check_docs(root, "org.collection")
            entry = {
                "doc": {
                    "filename": str(module),
                    "module": "example",
                    "description": ["Example."],
                    "short_description": "Example",
                },
                "examples": "- org.collection.example: {}",
            }
            with (
                patch.object(
                    subprocess, "check_output", return_value=json.dumps({"org.collection.example": entry})
                ),
                self.assertRaisesRegex(ValueError, "RETURN"),
            ):
                check.check_docs(root, "org.collection")


class GalaxyDeploymentTest(unittest.TestCase):
    def setUp(self):
        self.sha = "a" * 40
        self.digest = "b" * 64
        self.resolve = self.enterContext(patch.object(subprocess, "check_output", return_value=self.sha + "\n"))
        self.ancestor = self.enterContext(patch.object(subprocess, "run"))
        self.ancestor.return_value.returncode = 0
        self.release = self.enterContext(patch.object(verify_galaxy, "published_digest", return_value=self.digest))

    def test_manual_retry_uses_the_existing_release_for_both_tag_formats(self):
        for tag, filename in [
            ("ebdruplab.automation-v2.0.1", "ebdruplab-automation-2.0.1.tar.gz"),
            ("v5.2.0", "ebdruplab-semaphoreui-5.2.0.tar.gz"),
        ]:
            with self.subTest(tag=tag):
                self.assertEqual(verify_galaxy.verify(tag), (filename, self.digest))
                self.resolve.assert_called_with(
                    ["git", "rev-parse", "--verify", f"refs/tags/{tag}^{{commit}}"], text=True
                )
                self.ancestor.assert_called_with(["git", "merge-base", "--is-ancestor", self.sha, "HEAD"])
                self.release.assert_called_with(tag, self.sha, filename)

    def test_dispatch_requires_the_original_commit_and_digest(self):
        for commit, digest in [(self.sha, ""), ("", self.digest), ("c" * 40, self.digest), (self.sha, "d" * 64)]:
            with self.subTest(commit=commit, digest=digest), self.assertRaises(ValueError):
                verify_galaxy.verify("v5.2.0", expected_commit=commit, expected_digest=digest)
        self.assertEqual(
            verify_galaxy.verify("v5.2.0", expected_commit=self.sha, expected_digest=self.digest),
            ("ebdruplab-semaphoreui-5.2.0.tar.gz", self.digest),
        )

    def test_reject_unmerged_or_missing_release(self):
        self.ancestor.return_value.returncode = 1
        with self.assertRaisesRegex(ValueError, "selected branch"):
            verify_galaxy.verify("v5.2.0")
        self.release.assert_not_called()
        self.ancestor.return_value.returncode = 0
        self.release.return_value = None
        with self.assertRaisesRegex(ValueError, "digest"):
            verify_galaxy.verify("v5.2.0")

    def test_reject_invalid_tags_before_git_or_github_access(self):
        for tag in ("main", "--help", "../v5.2.0", "v5.2.0^", "v5.2.0\n", "v5.2.0\narchive=other"):
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                verify_galaxy.verify(tag)
        self.resolve.assert_not_called()
        self.release.assert_not_called()


def http_error(status):
    return HTTPError(galaxy.GALAXY, status, "test", {}, io.BytesIO())


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.path = Path(work.name) / "ebdruplab-semaphoreui-5.0.1.tar.gz"
        manifest = json.dumps(
            {"collection_info": {"namespace": "ebdruplab", "name": "semaphoreui", "version": "5.0.1"}}
        ).encode()
        with tarfile.open(self.path, "w:gz") as archive:
            header = tarfile.TarInfo("MANIFEST.json")
            header.size = len(manifest)
            archive.addfile(header, io.BytesIO(manifest))
        self.digest = hashlib.sha256(self.path.read_bytes()).hexdigest()
        self.sha = "a" * 40
        self.tag = "v5.0.1"
        self.ref = [{"ref": "refs/tags/" + self.tag, "object": {"type": "commit", "sha": self.sha}}]
        self.release = {
            "draft": False,
            "tag_name": self.tag,
            "body": "sha256:" + self.digest,
            "assets": [{"name": self.path.name, "state": "uploaded", "digest": "sha256:" + self.digest}],
        }
        self.http = self.enterContext(patch.object(galaxy, "urlopen"))
        self.sleep = self.enterContext(patch.object(galaxy.time, "sleep"))
        self.run = self.enterContext(patch.object(subprocess, "run"))
        self.output = self.enterContext(redirect_stdout(io.StringIO()))

    def published(self):
        return io.BytesIO(json.dumps({"artifact": {"sha256": self.digest}}).encode())

    def test_github_creation_then_rerun_without_local_build(self):
        with patch.object(github, "gh_api", side_effect=[[], self.ref, self.release, self.ref, self.release]):
            self.assertEqual(
                github.publish(self.tag, self.sha, self.path, "ebdruplab.semaphoreui"), self.digest
            )
            self.path.unlink()
            self.assertEqual(
                github.publish(self.tag, self.sha, self.path, "ebdruplab.semaphoreui"), self.digest
            )
        self.run.assert_called_once()
        command = self.run.call_args.args[0]
        self.assertEqual(command[:5], ["gh", "release", "create", self.tag, str(self.path)])
        self.assertEqual(command[command.index("--target") + 1], self.sha)

    def test_annotated_tag_must_resolve_to_the_merged_commit(self):
        refs = [{"ref": "refs/tags/" + self.tag, "object": {"type": "tag", "sha": "c" * 40}}]
        with patch.object(github, "gh_api", side_effect=[refs, self.ref[0], self.release]):
            digest = github.published_digest(self.tag, self.sha, self.path.name)
        self.assertEqual(digest, self.digest)
        self.run.assert_not_called()

    def test_tag_collision_or_changed_asset_fails_closed(self):
        with patch.object(github, "gh_api", return_value=self.ref), self.assertRaisesRegex(ValueError, "Tag"):
            github.publish(self.tag, "b" * 40, self.path, "ebdruplab.semaphoreui")
        for change in ({"assets": []}, {"body": "changed"}, {"draft": True}):
            with (
                patch.object(github, "gh_api", side_effect=[self.ref, dict(self.release, **change)]),
                self.assertRaises(ValueError),
            ):
                github.publish(self.tag, self.sha, self.path, "ebdruplab.semaphoreui")
        self.run.assert_not_called()

    def test_reject_corrupt_or_mislabeled_build_before_publication(self):
        with self.assertRaisesRegex(ValueError, "digest"):
            galaxy.publish(self.path, "0" * 64, "test")
        other = self.path.rename(self.path.with_name("ebdruplab-automation-5.0.1.tar.gz"))
        with self.assertRaisesRegex(ValueError, "manifest"):
            inspect_archive(other)
        self.http.assert_not_called()
        self.run.assert_not_called()

    def test_outage_and_later_retry_of_same_bytes(self):
        self.http.side_effect = [http_error(503) for _ in range(4)]
        with self.assertRaisesRegex(ValueError, "confirm"):
            galaxy.publish(self.path, self.digest, "secret")
        self.assertEqual(self.sleep.call_count, 3)
        self.run.assert_not_called()
        self.http.side_effect = [http_error(429), http_error(404), http_error(404), self.published()]
        self.run.return_value.returncode = 0
        galaxy.publish(self.path, self.digest, "secret")
        self.run.assert_called_once()
        self.assertIn(str(self.path), self.run.call_args.args[0])
        self.assertNotIn("secret", self.run.call_args.args[0])
        self.assertEqual(self.run.call_args.kwargs["env"]["ANSIBLE_GALAXY_SERVER_GALAXY_TOKEN"], "secret")
        self.assertNotIn("secret", self.output.getvalue())

    def test_missing_or_denied_token_is_never_logged(self):
        self.http.side_effect = [http_error(404) for _ in range(3)]
        with self.assertRaisesRegex(ValueError, "Missing GALAXY_TOKEN"):
            galaxy.publish(self.path, self.digest, "")
        for code in (401, 403):
            self.run.return_value = subprocess.CompletedProcess(
                [], 1, f"HTTP Code: {code}, Message: secret".encode()
            )
            with self.assertRaisesRegex(ValueError, "denied") as failure:
                galaxy.publish(self.path, self.digest, "secret")
            self.assertNotIn("secret", str(failure.exception))
        self.assertEqual(self.run.call_count, 2)
        self.sleep.assert_not_called()
        self.assertNotIn("secret", self.output.getvalue())

    def test_already_imported_version_must_match(self):
        self.http.side_effect = [self.published(), io.BytesIO(b'{"artifact":{"sha256":"different"}}')]
        galaxy.publish(self.path, self.digest, "unused")
        with self.assertRaisesRegex(ValueError, "different bytes"):
            galaxy.publish(self.path, self.digest, "unused")
        self.run.assert_not_called()

    def test_timeout_after_upload_never_causes_a_second_submission(self):
        self.http.side_effect = [http_error(404), http_error(503), self.published()]
        self.run.side_effect = subprocess.TimeoutExpired("ansible-galaxy", 420)
        galaxy.publish(self.path, self.digest, "secret")
        self.run.assert_called_once()


if __name__ == "__main__":
    unittest.main()
