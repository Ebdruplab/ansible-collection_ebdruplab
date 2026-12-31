
# Ebdruplab - Ansible Collections

This repository hosts Ansible collections maintained by Ebdruplab.

## Collections

* **`ebdruplab.semaphoreui`** - Modules and a role for managing Semaphore via its HTTP API.
  * 📚 [Documentation](ansible_collections/ebdruplab/semaphoreui/README.md)
  * 📦 [Ansible Galaxy](https://galaxy.ansible.com/ui/repo/published/ebdruplab/semaphoreui/)
  * 🚀 [GitHub Releases](https://github.com/Ebdruplab/ansible-collection_ebdruplab/releases)

> For any additional collections, see each collection's `README.md` inside its folder under `ansible_collections/ebdruplab/<collection_name>/`.

## Install (from Galaxy)

Install a collection from Ansible Galaxy:

```bash
ansible-galaxy collection install ebdruplab.<COLLECTION_NAME>
```

For example:

```bash
ansible-galaxy collection install ebdruplab.semaphoreui
```

Install a specific version:

```bash
ansible-galaxy collection install ebdruplab.semaphoreui:==5.2.0
```

## Install (from GitHub Releases)

Collections are automatically built, validated and packaged using GitHub Actions.

The same collection archive is distributed through GitHub Releases and Ansible Galaxy, ensuring consistent release artifacts across both distribution channels.

Pre-built collection packages are available on the
[GitHub Releases](https://github.com/Ebdruplab/ansible-collection_ebdruplab/releases) page.

No repository cloning or local collection build is required.

### Install a specific collection

Each collection is independently versioned and distributed as a separate `.tar.gz` archive.

```bash
ansible-galaxy collection install \
  "https://github.com/Ebdruplab/ansible-collection_ebdruplab/releases/download/<TAG>/ebdruplab-<COLLECTION_NAME>-<VERSION>.tar.gz"
```

Release tags follow these naming conventions:

| Collection | Release tag | Archive |
|---|---|---|
| `ebdruplab.semaphoreui` | `v<VERSION>` | `ebdruplab-semaphoreui-<VERSION>.tar.gz` |
| Other Ebdruplab collections | `ebdruplab.<COLLECTION_NAME>-v<VERSION>` | `ebdruplab-<COLLECTION_NAME>-<VERSION>.tar.gz` |

### Example: Semaphore UI

Install Semaphore UI version 5.2.0 from GitHub Releases:

```bash
ansible-galaxy collection install \
  https://github.com/Ebdruplab/ansible-collection_ebdruplab/releases/download/v5.2.0/ebdruplab-semaphoreui-5.2.0.tar.gz
```

To replace an existing installation, append `--force`:

```bash
ansible-galaxy collection install \
  https://github.com/Ebdruplab/ansible-collection_ebdruplab/releases/download/v5.2.0/ebdruplab-semaphoreui-5.2.0.tar.gz \
  --force
```

Replace `5.2.0` with an available release version.

### Install using requirements.yml

For reproducible deployments, CI/CD pipelines and automated dependency management, define the required collections in a `requirements.yml` file:

```yaml
---
collections:
  - name: https://github.com/Ebdruplab/ansible-collection_ebdruplab/releases/download/v5.2.0/ebdruplab-semaphoreui-5.2.0.tar.gz
    type: url
```

Additional collections from this repository can be added as separate entries, each pinned to its own release version.

Install the specified collections:

```bash
ansible-galaxy collection install -r requirements.yml
```

### Verify release integrity

Each published collection archive is accompanied by its SHA-256 digest.

The release workflow verifies the archive manifest and checksum before publication to Ansible Galaxy.

To manually verify a downloaded archive:

```bash
sha256sum ebdruplab-semaphoreui-5.2.0.tar.gz
```

Compare the resulting digest with the SHA-256 digest recorded in the corresponding GitHub Release.

### Publish or retry a Galaxy release

A merged release PR publishes the archive on GitHub and starts
[Publish Ansible Galaxy release](https://github.com/Ebdruplab/ansible-collection_ebdruplab/actions/workflows/publish-galaxy.yml)
on the default branch. Check that run for deployment approval and the Galaxy import result.
Keep the `galaxy` environment restricted to `main` and `master`.

If the archive already exists but the deployment was blocked, open that workflow,
choose **Run workflow** on `main`, and enter the published tag, for example
`ebdruplab.automation-v2.0.1` or `v5.2.0`. Review the deployment when prompted.
The workflow verifies the tag's commit, archive name and SHA-256 digest.
It reuses the GitHub archive and skips the upload if Galaxy already has identical bytes.

### Verify installed collections

List all installed Ebdruplab collections:

```bash
ansible-galaxy collection list | grep ebdruplab
```

Verify a specific collection:

```bash
ansible-galaxy collection list ebdruplab.semaphoreui
```

List available Semaphore UI modules:

```bash
ansible-doc -t module -l | grep '^ebdruplab\.semaphoreui\.'
```

### Installation methods

| Method | Recommended use |
|---|---|
| Ansible Galaxy | Standard collection installation |
| GitHub Releases | Direct installation of published collection archives |
| `requirements.yml` | Reproducible deployments and CI/CD |
| Local source | Development, testing and contributions |

For additional installation options, see the
[official Ansible collection installation documentation](https://docs.ansible.com/projects/ansible/latest/collections_guide/collections_installing.html).

## Install (from source)

Clone the repository:

```bash
git clone https://github.com/Ebdruplab/ansible-collection_ebdruplab.git
cd ansible-collection_ebdruplab
```

Select the collection to build and install:

```bash
COLLECTION_NAME=semaphoreui
VERSION=5.2.0

ansible-galaxy collection build \
  "ansible_collections/ebdruplab/${COLLECTION_NAME}" \
  --output-path dist \
  --force

ansible-galaxy collection install \
  "./dist/ebdruplab-${COLLECTION_NAME}-${VERSION}.tar.gz" \
  --force
```

Replace `COLLECTION_NAME` with the desired collection and `VERSION` with
the version defined in its `galaxy.yml`.

Each collection can be built and installed independently.

## Contributing

* Open issues and PRs against this repo.
* Keep module docs (`DOCUMENTATION`, `EXAMPLES`, `RETURN`) valid so `ansible-doc` works.
* Validate module documentation using:

  ```bash
  COLLECTION_NAME=semaphoreui

  ansible-doc -t module $(ansible-doc -t module -l | awk -v prefix="ebdruplab.${COLLECTION_NAME}." 'index($1, prefix) == 1 {print $1}')
  ```

## License

MIT - see [LICENSE](LICENSE).
