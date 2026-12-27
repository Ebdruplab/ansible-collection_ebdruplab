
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

## Building and publishing Semaphore UI

From the repository root, check out the release branch or tag and run the
smoke test against a disposable local Docker instance. Set the version to
the one in that branch's `galaxy.yml`.

```bash
version=4.1.0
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
