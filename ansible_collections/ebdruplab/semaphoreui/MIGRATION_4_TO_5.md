# Migrating ebdruplab.semaphoreui from 4.x to 5.2.0

All 92 modules from 4.1.0 are still available. The collection still requires
Ansible Core 2.16 or later. This guide covers the Ansible collection.
Check the [API coverage report](docs/API_COVERAGE.md) for Semaphore server
versions and edition-specific endpoints.

**Review create tasks first.** A playbook that used to create a fresh object
on every run can now return an existing ID with `changed: false`. Check any
later cleanup task that deletes the returned ID. It could delete an object
that existed before the play started.

## Choose the intended behavior

| What the playbook should do | What to use in 5.2.0 |
| --- | --- |
| Ensure a named resource exists | Use `state: present` on the create modules below. One exact match is reused. Multiple matches fail. |
| Create a separate object on every run | Use `state: create` on modules that support it. The server may reject duplicates. |
| Change an existing resource | Use its update module with the resource ID. Resolve a unique name with `project_resource_lookup` if needed. |
| Assign a project member a different role | Use `project_user_update`. `project_user_create` skips matching assignments and rejects conflicting roles. |
| Rotate an existing credential | Use `project_key_update` or `project_environment_update` with an explicit rotation condition and `no_log: true`. |

### Which defaults changed?

| First release | Create modules that now default to `state: present` | Match |
| --- | --- | --- |
| 5.0.2 | `project_inventory_create`, `project_repository_create`, `project_template_create`, `project_key_create`, `project_view_create` | Exact project-scoped name, or title for views. Supply `inventory.name`. A key must also match the requested type. |
| 5.1.0 | `project_schedule_create`, `project_integration_create` | Exact name in the project |
| 5.1.0 | `project_integration_matcher_create`, `project_integration_extraction_create`, `project_integration_extraction_value_create` | Exact name in the integration |
| 5.1.0 | `user_create` | Exact username and case-insensitive email match. A repeat leaves the password and grants alone. |

Name matching is case-sensitive. These modules ensure existence and leave
other settings on an existing match alone. Serialize concurrent creates
for the same name because two callers can both see a missing object.

**Coming from early 4.0 releases?** Version 4.0.0 created projects and
environments unconditionally. By 4.1.0, `project_create` and
`project_environment_create` already defaulted to `state: present`. These
two modules can **update** a match. `project_create` applies defaults for
omitted fields, so use `project_update` for a partial edit. Supply a stable
ID for a rename. Creating an environment skips existing secrets matching
name and type. Explicitly supplying a secret to `project_environment_update`
rotates it on every run.

### Example for a reusable view

This task is safe to repeat when one view has the title `Deployments`.
To request a fresh view each time, change `state: present` to `state: create`.
Use `project_view_update` to change an existing view's position.

```yaml
- name: Ensure the deployment view exists
  ebdruplab.semaphoreui.project_view_create:
    host: "{{ semaphore_host }}"
    port: "{{ semaphore_port }}"
    api_token: "{{ semaphore_token }}"
    project_id: 42
    title: Deployments
    state: present
  register: deployment_view
```

For temporary resources, guard the corresponding cleanup task with
`when: deployment_view is changed and deployment_view.view.id is defined`.
A check-mode preview can report a change without creating an ID.

## Check the connection and permissions

- Set `host` to the final origin, for example `https://semaphore.example.org`,
  and set `port` separately to `443`. Omit `/api`. Login and password updates
  do not follow redirects. Login requires HTTP 204 and a session cookie.
- Test with the same account used in automation. Create, update and delete
  tasks can now read the current state before writing, even in check mode.
  A write-only token may receive HTTP 403. Check list and item access for
  the relevant resources.
- `websocket_status` now checks an authenticated upgrade at `/api/ws`.
  Configure the reverse proxy to forward the upgrade. Replace conditions
  such as `ws.status == 200` with `ws.reachable`. A valid upgrade returns 101.
- Set `project_backup` and `project_deploy` connection variables explicitly
  if you relied on early 4.0 defaults. Both roles accept shared
  `ebdruplab_semaphore_host`, `ebdruplab_semaphore_port` and
  `ebdruplab_semaphore_api_token`, or username and password. Role-specific
  variables take precedence.
- Version 5.2.0 fixes token-only membership management in `project_deploy`.
  It also resolves the project ID on each invocation, so a second update
  in the same play targets the selected project. Verify both IDs when
  migrating a play that manages several projects.
- For `project_backup`, a forced ID that conflicts with the selected name
  now fails. Use a single selector to avoid conflicting extra variables.

## Review role settings

For a name-based backup, `project_backup` selects the first matching project.
To disambiguate, set `project_backup_project_id` and leave
`project_backup_project_name` empty.

Review the [deployment role settings](roles/project_deploy/README.md) before
running an existing configuration. These four options default to false.

- `project_deploy_force_project_creation` still calls `project_create` with
  `state: present`. It can update a single matching project. Choose a unique
  project name when deploying a separate copy.
- **`project_deploy_force_project_delete` deletes all matching projects.**
  Never use it to resolve duplicates during migration.
- `project_deploy_variable_delete` can prune resources omitted from the
  configuration. Leave it off when testing a partial configuration.
- `project_deploy_force_project_update` normally selects the first matching
  project and passes supplied environment secrets to the update module.
  Omit those secrets to keep their current values.
  For a metadata-only change to an existing access key, set
  `override_secret: false` on that key.

## Test a project before rollout

Record the installed version with `ansible-galaxy collection list ebdruplab.semaphoreui`.
Keep the old playbooks and dependency pin. Back up the project and retain
the original vaulted secrets separately.

Install 5.2.0 in a separate test environment. Run the following in Bash
from this collection's directory in the source checkout. Replace the
host and project ID with those of your test instance.

```bash
export ANSIBLE_COLLECTIONS_PATH="$(mktemp -d)"
ansible-galaxy collection install 'ebdruplab.semaphoreui:==5.2.0' -p "$ANSIBLE_COLLECTIONS_PATH"
export SEMAPHORE_HOST=https://semaphore.example.org
export SEMAPHORE_PORT=443
read -rsp 'Semaphore API token: ' SEMAPHORE_API_TOKEN && echo
export SEMAPHORE_API_TOKEN
ansible-playbook -i localhost, examples/migration_4_to_5.yml --check -e semaphore_project_id=42
unset SEMAPHORE_API_TOKEN
```

The [read-only playbook](examples/migration_4_to_5.yml) checks environments,
inventories, keys, repositories, templates and views. It fails on duplicate
names and reports the resource kind and IDs. Add `-e check_websocket=true`
to check the handshake. Limit the scan with
`-e '{"semaphore_resources":["inventory","template"]}'` if those are the only
resources your playbook manages. On 5.2.0, run a second scan with
`-e '{"semaphore_resources":["integration","schedule"]}'` to check integration
and schedule names, including inactive schedules. An explicit list replaces
the default set.

1. Review any conflicts in Semaphore. Rename ambiguous resources or target
   individual IDs. Check project names, nested integration rules and
   usernames separately. The default scan cannot verify write
   permissions or secret values.
2. Run your own playbooks in check mode, then twice against a disposable
   project. Compare resource IDs, handler runs, changes and cleanup actions.
   Exclude intentional actions such as job submission, token creation and
   password rotation from the second run unless you want them repeated.
3. Pin the tested collection version in your deployment requirements.
   To roll back, restore the original 4.x pin and matching playbooks.
   Changing the installed collection cannot undo server-side writes.

For example, pin the tested version in `requirements.yml` and install with
`ansible-galaxy collection install -r requirements.yml`.

```yaml
collections:
  - name: ebdruplab.semaphoreui
    version: "5.2.0"
```

## Review registered results and conditions

| If your playbook uses… | Check this behavior |
| --- | --- |
| `notify`, `when: result.changed` or `failed_when` | A successful repeat can return `changed: false`, `updated: false` or `deleted: false`. Check the intended state instead of requiring a write or HTTP 201/204. |
| Check-mode assertions | Test whether `planned`, `planned_action` and `skipped_execution` are defined before using them. A reused view can omit all three. New view previews include only `project_id` and `title` in `planned`. Task start previews include only `project_id` and `template_id`. |
| `project_template_create` | A reused template can omit `attempts` and `request`. Use `result.template.id` after a successful normal run. |
| `project_key_create` | `result.key` exposes only available metadata fields `id`, `project_id`, `name` and `type`. The module still requires credentials on repeats. Supply them from your secret store. |
| `user_update` or `project_schedule_update` | Omitted `admin`, `alert` and schedule `active` values are preserved. Set them explicitly when changing them. |
| `schedule.active` | Use native YAML `true` or `false` and verify the schedule after rollout. Version 4.1 treated the string `"false"` as true. Version 5.1 parses it as false and rejects unrecognized boolean strings. |
| `events` with `last_only: true` | The client now requests `/api/events/last`. Remove any proxy workaround for the old `/events/last` route. |
| `project_task_cancel` | Allow a GET on the task and a POST to its `/stop` route. Finished tasks and tasks already stopping normally return `cancelled: false`. |
| `user_token_delete` | Missing or expired tokens are skipped. Short or ambiguous token prefixes can fail. |
| `project_integration_extraction_create` | Use lowercase `extraction.variable_type` values such as `json` or `environment`. |
| Matcher and extraction deletes | The module verifies removal. A server that acknowledges deletion but retains the rule now causes a failure. |

See the [changelog](CHANGELOG.rst) for release-by-release changes and
the [collection README](README.md) for working examples.
