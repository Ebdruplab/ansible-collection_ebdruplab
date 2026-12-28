
# Ebdruplab — Ansible Collections

This repository hosts Ansible collections maintained by Ebdruplab.

## Collections

* **`ebdruplab.semaphoreui`** — Modules and a role for managing Semaphore via its HTTP API.
  📚 Docs: [https://github.com/Ebdruplab/ansible-collection\_ebdruplab/blob/main/ansible\_collections/ebdruplab/semaphoreui/README.md](https://github.com/Ebdruplab/ansible-collection_ebdruplab/blob/main/ansible_collections/ebdruplab/semaphoreui/README.md)

> For any additional collections, see each collection’s `README.md` inside its folder under `ansible_collections/ebdruplab/<collection_name>/`.

## Install (from Galaxy)

```bash
ansible-galaxy collection install ebdruplab.<COLLECTION_NAME>
```

## Install (from source)

```bash
# From repo root
ansible-galaxy collection build ansible_collections/ebdruplab/<COLLECTION_NAME>
ansible-galaxy collection install ./ebdruplab-semaphoreui-*.tar.gz --force
```

## Contributing

* Open issues and PRs against this repo.
* Use this author entry in every module's `DOCUMENTATION` block.

  ```yaml
  author:
    - "Kristian Ebdrup (@kris9854)"
  ```

* Keep module docs (`DOCUMENTATION`, `EXAMPLES`, `RETURN`) valid so `ansible-doc` works.
  * An example of a script to check this `ansible-doc -t module $(ansible-doc -t module -l | awk '/^ebdruplab\.<COLLECTION_NAME>\./{print $1}')`

## License

MIT — see `LICENSE`.

## Releasing a collection

The [release workflow](.github/workflows/collection-release.yml) runs checks on
pull requests into `main` or `master`. Only a merged PR from this repository
can publish. Closing an unmerged PR, pushing a tag or pushing directly to
the target branch does not publish.

1. Change one collection under `ansible_collections/<namespace>/<name>/`.
   Shared files such as this README can accompany it. Split changes to two
   collections into separate PRs, even when both use the same version.
2. Increase the stable `X.Y.Z` version in that collection's `galaxy.yml`.
   Its namespace and name must match the directory. Update the changelog.
3. Open a PR from `release/5.0.1` or `release/v5.0.1` for version `5.0.1`.
   We also accept `bug/*` and `bugfix/*`. For issue names such as
   `bugfix/30-project-create`, the bumped metadata determines the release.
   A version in the bug branch name must match the metadata.
4. Review the checks before merging. The workflow loads the changed
   collection's modules and callbacks with `ansible-doc`, validates module
   examples and return fields, and runs the release and collection unit tests.

After merge, validation runs again at the merge commit. The workflow builds
one archive, checks its manifest and publishes a GitHub Release with the
archive and its SHA-256 digest. Semaphore keeps tags such as `v5.0.1`.
Other collections use tags such as `ebdruplab.automation-v2.0.1` to avoid
collisions. A conflicting tag or an incomplete release stops publication.

The Galaxy job downloads the GitHub asset, verifies its digest and manifest,
publishes it and checks the Galaxy version's digest. A matching version is a
successful retry. A different digest for the same version stops the job.

### One-time GitHub setup

- Under **Settings → Environments**, create [an environment named
  `galaxy`](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments).
  Restrict deployments to the `main` and `master` branches. Consider a
  required reviewer for Galaxy publication. Protect those branches and
  review changes to workflow and release scripts before merging.
- Add `GALAXY_TOKEN` as an **environment secret** there. Use a
  [Galaxy API token](https://docs.ansible.com/projects/ansible/latest/dev_guide/developing_collections_distributing.html#getting-your-api-token)
  for an account authorized to publish to the namespace. Keep it out of
  git, PRs and command-line arguments. Only the Galaxy upload step receives
  the secret. Revoke and replace any exposed token.
- Allow the built-in `GITHUB_TOKEN` to write repository contents for the
  GitHub release job. Check that tag rules permit release creation.
  The validation and Galaxy jobs use read-only repository access.

### Recovering a failed publication

The GitHub release survives a Galaxy failure. In **Actions → Ansible
collection release**, select the run for the **merged** PR and choose
**Re-run failed jobs**. The retry downloads the original archive. A full
rerun also reuses an existing release at that commit.

| Failure | What to do |
|---|---|
| HTTP 503, 429, network error or timeout | The job retries version lookups after 5, 15 and 30 seconds. An upload may already have reached Galaxy. Wait for recovery and rerun the failed job. |
| Missing token, HTTP 401 or 403 | Check the account's namespace permissions, update the `galaxy` environment secret and rerun the failed job. Never paste the token in a log or issue. |
| Import rejected | Check the import details on Galaxy. If the archive needs a fix, release a new version. |
| Tag, manifest or digest conflict | Inspect the release and collection history. Keep published versions intact and use a new version for different bytes. |

GitHub [allows reruns for 30 days](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs).
For a later retry, download the original archive from GitHub Releases and use
the SHA-256 recorded in that release. Run the following in Bash with Python
3.12 and Ansible Core installed, from a trusted checkout of that tag.

```bash
read -rp 'Release SHA-256 (hex digits only): ' digest
read -rsp 'Galaxy token: ' GALAXY_TOKEN && echo
GALAXY_TOKEN="$GALAXY_TOKEN" python3 scripts/publish_galaxy.py ./ebdruplab-semaphoreui-5.0.1.tar.gz "$digest"
unset GALAXY_TOKEN
```

## Building and publishing Semaphore UI locally

From the repository root, check out the release branch or tag and run the
smoke test against a disposable local Docker instance. Set the version to
the one in that branch's `galaxy.yml`.

```bash
version=5.0.2
bash ansible_collections/ebdruplab/semaphoreui/tests/scripts/run_release_smoke_test.sh
ansible-playbook -i localhost, scripts/pb-build_and_publish.yml --tags build -e "expected_version=$version"
```

The build writes `dist/ebdruplab-semaphoreui-<version>.tar.gz`. To publish
that archive, run the following command and enter your Galaxy token at the
private prompt. Automation can supply the token through `GALAXY_TOKEN`.

```bash
ansible-playbook -i localhost, scripts/pb-build_and_publish.yml --tags publish -e "expected_version=$version"
```

The publish step checks the archive's namespace, name and version against
`galaxy.yml`. It uses the existing archive without rebuilding it.
