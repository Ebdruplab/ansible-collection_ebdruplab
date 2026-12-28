"""Validate the collection selected by a pull request from the repository root."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import yaml

VERSION = r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}"
COLLECTION = re.compile(r"ansible_collections/([a-z][a-z0-9_]*)/([a-z][a-z0-9_]*)/")


def select_collection(paths):
    # Include deletions and both sides of renames, even when galaxy.yml disappeared.
    roots = {m.groups() for path in paths if (m := COLLECTION.match(path))}
    if len(roots) != 1:
        raise ValueError(
            f"Expected changes in exactly one collection, found {len(roots)}. Split mixed releases."
        )
    namespace, name = roots.pop()
    return Path("ansible_collections", namespace, name)


def validate_version(branch, version, previous):
    if not isinstance(version, str) or not re.fullmatch(VERSION, version):
        raise ValueError("galaxy.yml must declare a stable X.Y.Z version.")
    if branch.startswith("release/"):
        if branch not in (f"release/{version}", f"release/v{version}"):
            raise ValueError(
                f"Release branch must match galaxy.yml (release/{version} or release/v{version})."
            )
    elif re.fullmatch(r"(?:bug|bugfix)/.+", branch):
        # Issue-based names such as bugfix/30-project-create carry no version.
        versions = re.findall(r"(?<![0-9.])[0-9]+\.[0-9]+\.[0-9]+(?![0-9.])", branch)
        if versions and versions != [version]:
            raise ValueError(f"Bug branch version must match galaxy.yml ({version}).")
    else:
        raise ValueError("Expected a release/, bug/ or bugfix/ branch.")
    if previous is not None:
        if not isinstance(previous, str) or not re.fullmatch(VERSION, previous):
            raise ValueError("Cannot verify the previous collection version.")
        if tuple(map(int, version.split("."))) <= tuple(map(int, previous.split("."))):
            raise ValueError(f"Increase the collection version beyond {previous} before releasing.")


def identify(base, branch):
    subprocess.run(["git", "merge-base", "--is-ancestor", base, "HEAD"], check=True)
    changed = (
        subprocess.check_output(
            ["git", "diff", "--no-renames", "--name-only", "-z", base, "HEAD", "--", "ansible_collections"]
        )
        .decode()
        .split("\0")
    )
    root = select_collection(changed)
    metadata = root / "galaxy.yml"
    if not metadata.is_file() or metadata.resolve() != Path.cwd() / metadata:
        raise ValueError(f"Missing or redirected collection metadata at {metadata}.")
    data = yaml.safe_load(metadata.read_text(encoding="utf-8"))
    namespace, name = root.parts[1:]
    if (data["namespace"], data["name"]) != (namespace, name):
        raise ValueError(f"Collection namespace or name disagrees with {metadata}.")
    old = subprocess.check_output(["git", "ls-tree", base, "--", str(metadata)])
    previous = None
    if old:
        previous = yaml.safe_load(subprocess.check_output(["git", "show", f"{base}:{metadata}"]))["version"]
    version = data["version"]
    validate_version(branch, version, previous)
    fqcn = f"{namespace}.{name}"
    # Preserve the repository's existing public Semaphore tag format.
    tag = f"v{version}" if fqcn == "ebdruplab.semaphoreui" else f"{fqcn}-v{version}"
    return root, {
        "collection": fqcn,
        "version": version,
        "tag": tag,
        "archive": f"{namespace}-{name}-{version}.tar.gz",
    }


def check_docs(root, collection):
    env = dict(
        os.environ,
        ANSIBLE_COLLECTIONS_PATH=str(root.resolve().parents[2]),
        ANSIBLE_COLLECTIONS_SCAN_SYS_PATH="false",
    )
    count = 0
    for kind in ("module", "callback"):
        folder = root / "plugins" / ("modules" if kind == "module" else kind)
        files = {
            f"{collection}.{'.'.join(path.relative_to(folder).with_suffix('').parts)}": path
            for path in sorted(folder.rglob("*.py"))
            if path.name != "__init__.py"
        }
        if not files:
            continue
        command = ["ansible-doc", "-t", kind]
        results = json.loads(subprocess.check_output([*command, "--json", *files], env=env))
        # ansible-doc can warn about a missing plugin and still return success.
        for fqcn, path in files.items():
            entry = results.get(fqcn) or {}
            doc = entry.get("doc") or {}
            if not (
                doc.get("description")
                and doc.get("short_description")
                and Path(doc.get("filename", "")).resolve() == path.resolve()
                and doc.get("module" if kind == "module" else "name") == path.stem
            ):
                raise ValueError(f"Missing or incorrect DOCUMENTATION for {fqcn} in {path}.")
            if kind == "module":
                examples = entry.get("examples") or ""
                tasks = yaml.safe_load(examples)
                if not isinstance(tasks, list) or not any(isinstance(t, dict) and fqcn in t for t in tasks):
                    raise ValueError(f"Provide valid YAML EXAMPLES using {fqcn} in {path}.")
                returns = entry.get("return")
                if (
                    not isinstance(returns, dict)
                    or not returns
                    or not all(
                        isinstance(field, dict) and field.get("description") for field in returns.values()
                    )
                ):
                    raise ValueError(f"Provide a RETURN mapping with field descriptions in {path}.")
        # Also exercise Ansible's human-readable formatter.
        subprocess.run([*command, *files], env=env, stdout=subprocess.DEVNULL, check=True)
        print(f"Validated {len(files)} {kind} documents in {collection}.")
        count += len(files)
    if not count:
        raise ValueError(f"No module or callback documentation found in {root}.")


if __name__ == "__main__":
    try:
        root, release = identify(*sys.argv[1:])
        check_docs(root, release["collection"])
        print(f"Validated {release['archive']} for {release['tag']}.")
        if "GITHUB_OUTPUT" in os.environ:
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as outputs:
                for key, value in release.items():
                    print(f"{key}={value}", file=outputs)
    except (ValueError, KeyError, yaml.YAMLError) as exc:
        sys.exit(f"Collection validation failed: {exc}")
