Changelog
=========

Version 5.2.0
-------------

- Request gzip compression for API reads and send more compact JSON for
  writes. Webhook payloads keep their original byte format for signatures.
- Share URL validation, query encoding and response handling across read
  modules. These reads now support a server path prefix and omit response
  bodies from HTTP errors.
- Reduce memory use in project audits and skip sorting unrelated records.
  Audits reject ambiguous pagination headers before reporting results.
- Avoid redundant template updates and retries, and skip polling when
  Semaphore already returned a completed task.
- Add a 4.x migration guide and a read-only playbook to check for duplicate
  names and optionally test the WebSocket connection. The duplicate audit
  now accepts ``integration`` and ``schedule`` as opt-in resource types.
- Reject partial lookup responses before reading their bodies. Limit poll
  request timeouts to the remaining wait and release earlier responses
  before sleeping.
- Summarize task and workflow history in one pass and keep only the samples
  needed for exact duration statistics.
- Reuse deployment lists for empty sections when no pruning is possible.
  Build template lookup maps once per list and skip unused user lookups.
  Membership tasks now accept an API token without a session cookie.
- Resolve the project ID on every deployment so a second invocation in
  the same play cannot reuse the previous project's ID when updating.
- Skip project listing for ID-only backups. A forced ID that conflicts
  with the project selected by name now fails before fetching its data.

Version 5.1.0
-------------

- Added repeat-run checks for schedules, integrations, rules, accounts,
  memberships, role assignments and shared resources. Use ``state=create``
  for unconditional creation where supported. Updates preserve omitted
  profile fields, integration settings, inventory and repository settings.
- Compare environment JSON by content and reuse matching secrets by
  name and type. Skip redundant metadata-only key updates and stop
  requests for completed tasks and workflows.
- Check membership roles without relying on order. Skip missing resources
  on deletion and verify integration rule removal, including old servers
  that return success without deleting the rule.
- Added optional POST updates to the five role and runner modules, and
  introduced ``login_oidc``, ``runner_agent`` and ``terraform_backend``.
  The coverage report maps all 269 HTTP operations on Semaphore v2.20.26.
- Included project audits, task submission and waiting, workflow graphs
  and activity reports in the module inventory and API action group.

Version 5.0.2
-------------

- Prevent repeated inventory, repository, template, access key and view
  creation. The new default, ``state=present``, reuses one exact project-scoped
  name or title and rejects ambiguous matches. Set ``state=create`` to keep
  the previous unconditional creation behavior. Inventories need a name in
  present mode.
- Check mode looks up existing resources without writing. Key results contain
  metadata only. Use explicit update modules to change existing resources.
- Reject invalid and incomplete lookup responses before creating a resource.
  Added regression tests and live repeat-run checks for all five modules.

Version 5.0.1
-------------

- Added ``project_resource_lookup`` to resolve an exact resource name to an
  ID. Ambiguous names fail and missing names return ``found=false``.
- Added ``terraform_backend_info`` to read the state serial and format
  version from a Terraform HTTP backend alias without returning state data.
- Completed examples and return documentation for the environment and
  integration matcher modules and corrected the ``project_tasks_list`` example.
- Added pull request checks and GitHub release archives for retryable
  publication of the same build to Ansible Galaxy.

Version 5.0.0
-------------

Upgrade notes
~~~~~~~~~~~~~

- This version adds 64 modules to the 92 in 4.1.0. Some operations need a
  newer server or a subscription. Check the API coverage report before
  enabling them in a playbook.
- The WebSocket check now requires a successful authenticated upgrade.
  Configure proxies to forward WebSocket upgrade requests to /api/ws.
- Login and password updates use the shared HTTP client. Supply the scheme
  and hostname in ``host``, specify ``port`` separately and use the final API
  host because the client does not follow redirects.

New features
~~~~~~~~~~~~

- Added ``login_status`` and ``login_verify`` for checking a session, answering
  a pending one-time passcode challenge and explicitly requesting recovery.
- Added ``user_totp`` to enroll an authenticator, retrieve its QR image and
  remove a specific enrollment. Added ``user_ldap_link`` to link a directory
  identity to the authenticated account.
- Added optional ``method`` and ``provider`` arguments to ``login`` and
  ``current_password`` to ``user_password_update`` for self-service changes.
- Added project and instance management modules for task history and
  approvals, schedules, references, integrations, runners, roles, permissions,
  workflows, Terraform inventories, audit events and system settings.
- Added the ``ebdruplab.semaphoreui.api`` action group for shared connection
  settings in playbooks.

Bug fixes
~~~~~~~~~

- Fixed the task stop route, recent events URL and authenticated WebSocket
  handshake in ``project_task_cancel``, ``events`` and ``websocket_status``.

Documentation
~~~~~~~~~~~~~

- Updated the module list and mapped 156 modules to 252 HTTP operations on
  Semaphore v2.20.26 with a comparison to v2.18.12.

Version 4.1.0
-------------

Bug fixes
~~~~~~~~~

- Fixed #30. Repeated runs of ``project_create`` with ``state=present`` and
  ``project_update`` now report no change when Semaphore omits disabled alerts
  or a zero parallel task limit. Both modules ignore ``demo`` for existing
  projects, including in check mode. Project updates also preserve the
  server-assigned project type.
- Partial ``project_update`` requests now preserve omitted project settings,
  including the project name and alert configuration.

Packaging
~~~~~~~~~

- Excluded generated test backups, test output and local lint caches from
  collection archives.

Tests
~~~~~

- Added regression coverage for repeated project creation by name and ID,
  check mode, zero values and partial updates.

Version 4.0.4
-------------

Bug fixes
~~~~~~~~~

- Prevented environment secret values from being written to Ansible output
  during ``project_deploy`` validation.
- ``project_backup`` now supports templates without a ``view_id`` (templates
  that are not assigned to a Semaphore board view).
- ``project_backup`` now supports Bash and other templates that do not have an
  ``inventory_id``.
- ``project_backup`` now preserves environments whose API response contains
  empty ``env`` or ``json`` strings.

Tests
~~~~~

- Added a regression test for templates without a board view.
- Added a regression test for templates without an inventory.
- Added a Docker-based release smoke test covering direct environment updates,
  project deployment, backup, and repeated-run stability.

Version 4.0.3
-------------

Bug fixes
~~~~~~~~~

- Fixed ``ebdruplab.semaphoreui.project_environment_update`` to send a complete,
  identity-preserving PUT payload. Updating an environment no longer risks being
  treated as a new resource by Semaphore.
- Environment secrets supplied to ``project_environment_update`` now update a
  matching existing secret instead of always creating another one.
- Added ``state: present`` and ``lookup_name`` to
  ``ebdruplab.semaphoreui.project_environment_create`` so direct playbooks can
  look up, create, update, and rename environments without duplicate resources.
- ``project_deploy`` supports ``existing_name`` for rename-safe environment
  lookup.

Tests
~~~~~

- Added environment integration coverage for repeated ``state: present`` and
  update operations, including preservation of the original resource ID.

Version 4.0.2
-------------

Bug fixes
~~~~~~~~~

- Improved ``ebdruplab.semaphoreui.project_deploy`` validation for backup-based restores.
  - If ``project_backup_vault_variables`` is defined, the role now fails early when any listed vault variable is missing.
  - This validation now happens before checking ``project_deploy_config.project.name``, so missing vaulted secrets produce a clearer error first.
- Fixed a bug where setting the `ebdruplab_semaphore_*` variables ended up not taking effect - `ebdruplab.semaphoreui.project_deploy` and `ebdruplab.semaphoreui.project_backup`

Version 4.0.1
-------------

Bug fixes
~~~~~~~~~

- Improved shared connection variable support for the high-level roles.
  - ``ebdruplab.semaphoreui.project_deploy`` now accepts the shared
    ``ebdruplab_semaphore_host``, ``ebdruplab_semaphore_port``,
    ``ebdruplab_semaphore_username``, ``ebdruplab_semaphore_password``, and
    ``ebdruplab_semaphore_api_token`` variables as fallbacks for the
    role-specific ``project_deploy_semaphore_*`` connection settings.
  - ``ebdruplab.semaphoreui.project_backup`` continues to support the shared
    ``ebdruplab_semaphore_*`` variables, and its validation messages now make
    that behavior explicit.

Documentation
~~~~~~~~~~~~~

- Updated the ``project_deploy`` and ``project_backup`` role READMEs to show
  that either the role-specific connection variables or the shared
  ``ebdruplab_semaphore_*`` variables can be used.

Version 4.0.0
-------------

Changes since Version 3.0.0
~~~~~~~~~~~~~~~~~~~~~~~~~~~

- Added the new high-level role ``ebdruplab.semaphoreui.project_backup``.
  - Reads an existing Semaphore project and writes it as a ``project_deploy``-compatible YAML file.
  - Collects project settings, users, keys, repositories, views, inventories, environments, templates, schedules, integrations, and integration extraction values.
  - Replaces secret values with Ansible Vault placeholders and also writes the generated placeholder names under ``project_backup_vault_variables``.
  - Makes it easier to back up an existing project, keep it in Git, and later redeploy it with ``ebdruplab.semaphoreui.project_deploy``.

- Expanded test coverage for the new backup flow.
  - Added integration coverage that verifies the generated backup structure, placeholder handling, and repeated-run stability.

- Improved the ``ebdruplab.semaphoreui.project_deploy`` role.
  - Continued the role overhaul around project synchronization, idempotence, and integration extraction value handling.
  - The role remains the main companion to ``project_backup`` for redeploying generated project YAML.

- Documentation overhaul.
  - Reworked the role README files to be simpler and easier to read.
  - Added a clearer usage guide for ``project_backup``, including what to do with generated vault variables.
  - Added simple example files for ``project_backup`` under ``roles/project_backup/examples/``.
  - Added simple example files for ``project_deploy`` under ``roles/project_deploy/examples/``.

Notes
~~~~~

- This release is versioned as ``4.0.0`` to mark the addition of the new backup role and the broader role/documentation overhaul since ``3.0.0``.

Version 3.0.0
-------------

Bug fixes
~~~~~~~~~

- **roles/project_deploy**
  - Fixed integration extraction value handling so ``project_deploy`` is idempotent when ``extraction_values`` are declared.
  - The role now lists existing extraction values, updates matching entries by name when fields drift, and only creates missing entries instead of appending duplicates on every run.

- **roles/project_deploy/tests**
  - Fixed snapshot normalization used by the integration test helpers.
  - Replaced ambiguous dot-notation access for ``keys`` with bracket access in test helpers and assertions, avoiding Jinja collisions with the dictionary ``keys()`` method.
  - Normalized captured project metadata so assertions remain stable even when the Semaphore project detail endpoint omits fields such as ``alert`` or ``max_parallel_tasks``.


Breaking changes
~~~~~~~~~~~~~~~~

- **Check mode behavior is now safe and non-mutating for write modules.**
  - Mutating modules no longer call ``POST``, ``PUT``, or ``DELETE`` when Ansible is run with ``--check``.
  - This is a behavioral change for users who previously relied on the old, incorrect behavior where some modules still modified Semaphore state during check mode.

- **Update modules now use predictive check mode where possible.**
  - The following modules read current state first, normalize managed fields, and in check mode return ``changed=True/False`` together with ``before`` and ``after`` data without calling the API:
    - ``project_update``
    - ``project_repository_update``
    - ``project_inventory_update``
    - ``project_environment_update``
    - ``project_template_update``
    - ``project_view_update``
  - Outside check mode these modules may now fail earlier if the preliminary ``GET`` used to fetch current state fails.

- **Delete modules now probe existence before delete.**
  - The following modules first check whether the target resource exists:
    - ``project_delete``
    - ``project_repository_delete``
    - ``project_inventory_delete``
    - ``project_environment_delete``
    - ``project_template_delete``
    - ``project_view_delete``
    - ``project_schedule_delete``
  - If the object is already absent they now return ``changed=False``.
  - In check mode they return ``changed=True`` with ``before`` data and do not send the delete request.
  - Outside check mode this can surface permission or lookup failures earlier because a ``GET`` now happens before the delete.

Changes
~~~~~~~

- Added shared helper support in ``plugins/module_utils/semaphore_api.py`` for:
  - non-throwing HTTP status handling
  - JSON probing helpers for predictive check mode
  - redaction of sensitive values in check-mode output

- Marked read-only modules that were incorrectly non-check-safe as check-mode-safe:
  - ``apps_list``
  - ``project_integration_get``
  - ``project_integration_list``
  - ``project_integration_extraction_value_list``
  - ``project_schedule_list``
  - ``project_user_list``

- Improved module documentation for the integration extraction value modules to make generated docs clearer and easier to follow:
  - ``project_integration_extraction_value_create``
  - ``project_integration_extraction_value_get``
  - ``project_integration_extraction_value_list``
  - ``project_integration_extraction_value_update``

Version 2.0.3
-------------

Role
----
- **Initial public release** of the role `ebdruplab.semaphoreui.deploy_semaphore_mcp`.
  - Installs `semaphore-mcp` locally via **pipx** (default) or **pip**.
  - **Preflight checks**:
    - Enforce supported OS: Ubuntu/Debian/Fedora and macOS (Darwin).
    - Fail fast if required variable `semaphore_mcp_api_token` is missing.
  - **Claude Desktop integration (optional)** when `semaphore_mcp_config_claude: true`:
    - Safely merges only missing keys under `mcpServers.semaphore` (does not overwrite existing values).
    - Adds `SEMAPHORE_URL` and `SEMAPHORE_API_TOKEN` if absent.
    - Adds `command`/`args` if absent and **warns** if an existing `command` differs.
    - OS-aware config paths for macOS/Linux and automatic file backups.
  - **Idempotent install & configure** tasks; organized tags: `install`, `configure`, `validate`, `semaphore`, `mcp`, `secrets`.
  - **Secret-safe logging** with `semaphore_mcp_no_log: true`.
  - Optional `MCP_LOG_LEVEL` via `semaphore_mcp_log_level`.
  - Wrapper/env management is **disabled by default** (`semaphore_mcp_manage_wrapper: false`) but available if needed.


Version 2.0.2
-------------
Minor bug fixes

Version 2.0.1
-------------

**Fetures, fixes and documentation**

- Adding new feature to the ``project_deploy`` role.
  - Added and reworked the role to be able to handle ``project_deploy_force_project_update``.
  - It will then update ``projects``, ``templates``, ``keys``, ``schedules``, ``integrations``, ``users_access``, ``inventories``, ``views``, ``environments`` and ``repositories``.

- **plugins/modules/project_integration_update.py**
  - Accepts both UI labels and slugs for auth_method (e.g., Token and token, HMAC and hmac).
  - Normalizes to API slugs and applies smart defaults for auth_header:
    - token → token
    - hmac → X-Hub-Signature-256
  - Resolves the error: “value of auth_method must be one of … got: token” when playbooks pass the slug.

- **plugins/modules/project_integration_create.py**
  - Documentation/examples clarified that labels and slugs are accepted.
  - Default header logic documented; task_params.environment is JSON-encoded when a dict/list is provided.

- **plugins/modules/project_template_update.py**
  - Rewrote DOCUMENTATION to satisfy ansible-doc (no nested mappings in a description list item; every (sub-)option has a description).
  - Added complete EXAMPLES.
  - Normalizes tags / skip_tags (list or string → newline-separated string).
  - Accepts task_params.tags, task_params.skip_tags, task_params.limit as string or list.
  - Maps common aliases (camelCase & legacy) to canonical fields.
  - Drops task_params and survey_vars for job templates (API quirk) to avoid 400s.

- **plugins/modules/semaphore_template_create.py**
  - Documentation aligned with the original example style while fixing invalid/missing bits to pass ansible-doc.
  - Fix: tags / skip_tags normalization; applies prompt_* via follow-up PUT (includes app and type to avoid “Invalid app id”).
  - Create fallbacks for job templates that reject task_params.allow_debug.

- **plugins/modules/project_repository_update.py**
  - Added missing description on all options/suboptions/returns to resolve:
    - “All (sub-)options and return values must have a 'description' field.”

Module Added
~~~~~~~~~~~~

- **user_password_update.py**
  Added so we are able to update user's password using Ansible.

- **project_key_update.py**
  Added so we are able to update keys using Ansible.

- **project_view_update.py**
  Added a way to update views using Ansible.

Module update
~~~~~~~~~~~~~
- **plugins/modules/project_integration_update.py**
  Fixed the documentation and fixed problems with updating integrations as there where a missing key.

- **project_backup.py**
  - ``plugins/modules/project_backup.py``: Hardened response handling
    - Now accepts ``bytes``, ``str``, or already-decoded ``dict`` from ``semaphore_get`` and normalizes to a Python ``dict``.
  - ``plugins/modules/project_backup.py``: Improved error messages
    - On non-200 responses, includes HTTP status **and** a readable response body (decodes bytes / dumps dicts) to aid debugging.
  - ``plugins/modules/project_backup.py``: Return metadata
    - Explicitly returns ``changed: false`` (read-only GET) and ``status`` (HTTP status code).
  - ``plugins/modules/project_backup.py``: Header cleanup
    - Removed unnecessary ``Content-Type: application/json`` header on GET requests.
  - ``plugins/modules/project_backup.py``: Robust URL construction
    - Uses ``host.rstrip("/")`` and passes named parameters (``url``, ``headers``, ``validate_certs``) to ``semaphore_get``.
  - ``plugins/modules/project_backup.py``: Documentation polish
    - Clarified endpoint path (``GET /api/project/{project_id}/backup``), examples include schedules discovery, and documented new return fields.

Role
----
- **roles/project_deploy**
  - Integration tasks now tolerate label/slug inputs and resolve template_id from either explicit template_id, template_name, or newly created templates.
  - Additional facts/maps and optional debug output to make schedule/integration resolution visible.
  - (Docs) Provided schedule management snippets clarifying create/update/prune flow.

Bug fixes
-------------

**Bug fix:**

- `ebdruplab.semaphoreui.project_user_update <https://github.com/Ebdruplab/Ansible-collection_ebdruplab/issues/4>`_

Version 2.0.0
-------------

Added
~~~~~

Module Added
^^^^^^^^^^^^

- **project_integration_create** — Added so we are able to create integrations through Ansible on the Semaphore UI platform.

Module changes
^^^^^^^^^^^^^^

- **project_inventory_create** — Added support for ``ssh_key_id`` (required) and ``become_key_id`` (optional) parameters.
- **project_inventory_update** — Added support for ``ssh_key_id`` and ``become_key_id`` parameters.

Roles added
^^^^^^^^^^^

- **project_deploy** — Added to support a high level YAML vars file to populate with project, inventory keys and more.

Version 2.0.4
-------------
Fixed bug: https://github.com/Ebdruplab/ansible-collection_ebdruplab/issues/11

Version 2.0.5
-------------
Fixed bug: https://github.com/Ebdruplab/ansible-collection_ebdruplab/issues/15

Version 2.0.6
-------------
- Add support for defining **integration extraction values** directly in `project_deploy`
- Map request data (e.g. headers) to **environment variables** for integration tasks
- **Backwards compatible** with existing integration configurations
- Extraction values are **optional and additive**
- Supports resolving integrations, templates, and secrets by **name or ID**

Version 2.0.7
-------------
- Fix for issue #19
