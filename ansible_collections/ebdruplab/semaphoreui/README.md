# Ansible Collection - `ebdruplab.semaphoreui`

This Ansible collection provides modules for automating the management of [Semaphore UI](https://semaphoreui.com), a modern web interface for Ansible. It allows users to manage projects, templates, inventories, environments, keys, tasks, schedules, users, views, and more directly from Ansible playbooks.

---

**Upgrading from 4.x?** Follow the [migration guide](MIGRATION_4_TO_5.md)
and [check a project for duplicate names](examples/migration_4_to_5.yml)
before running your existing playbooks with 5.2.0.

## Requirements

- Ansible Core 2.16 or later
- A Semaphore UI server and credentials with permission for the chosen operations

The release smoke tests run against SQLite. The [API coverage report](docs/API_COVERAGE.md)
maps 176 modules to 269 of the 269 HTTP operations in Semaphore UI v2.20.26 and flags
changes since v2.18.12. Some APIs require a particular edition or server configuration.

## Try the example

Run the [API example playbook](examples/semaphore_api.yml) from the root of this
repository in Bash. Enter an existing API token at the prompt.

```bash
export ANSIBLE_COLLECTIONS_PATH="$PWD"
export SEMAPHORE_HOST=http://127.0.0.1 SEMAPHORE_PORT=3000
read -rsp 'Semaphore API token: ' SEMAPHORE_API_TOKEN && echo
export SEMAPHORE_API_TOKEN
example=ansible_collections/ebdruplab/semaphoreui/examples/semaphore_api.yml
ansible-playbook -i localhost, "$example"
```

The default run reads your account and the first visible project, then shows
recent events and template activity. Choose a project with `-e semaphore_project_id=42`.
The playbook works in check mode for reads and starts no jobs.

For a write demonstration, use an account with permission to create and delete
projects. This creates a separate sample project, validates a cron expression,
creates a disabled schedule, updates a template description, checks dependencies
and removes the project in an `always` block. Run this on a test instance.

```bash
ansible-playbook -i localhost, "$example" -e semaphore_demo=true
unset SEMAPHORE_API_TOKEN
```

## Included modules

| Area | Modules |
|---|---|
| Authentication | `login`, `login_info`, `login_oidc`, `login_status`, `login_verify`, `logout` |
| Profile and identities | `user_get`, `user_options`, `user_identity`, `user_ldap_link`, `user_totp`, `user_token_create`, `user_token_get`, `user_token_delete` |
| Service | `ping`, `info`, `events`, `events_last`, `websocket_status`, `metrics` |
| Administration | `admin_info`, `audit_events`, `apps_list`, `app`, `cache_clear`, `cluster_info`, `cluster_tasks`, `system_options`, `subscription` |
| Users and roles | `user_create`, `user_list`, `user_update`, `user_delete`, `user_password_update`, `global_permissions`, `global_role`, `user_global_permissions`, `user_global_role`, `role_manage`, `role_mapping` |
| Runners | `runner`, `runner_tags`, `project_runner`, `project_runner_tags`, `runner_agent` |
| Projects | `project_list`, `project_get`, `project_create`, `project_update`, `project_delete`, `project_backup`, `project_restore`, `project_leave`, `project_cache_clear`, `project_events`, `project_events_last`, `project_notification_test`, `project_stats`, `project_refs`, `project_resource_lookup` |
| Project membership | `project_role`, `project_role_list`, `project_role_manage`, `project_user_list`, `project_user_get`, `project_user_create`, `project_user_update`, `project_user_delete` |
| Templates | `project_template_list`, `project_template_get`, `project_template_create`, `project_template_update`, `project_template_delete`, `project_template_description_update`, `project_template_inventory`, `project_template_permission`, `project_template_schedules`, `project_template_stop_all_tasks` |
| Schedules | `project_schedule_list`, `project_schedule_get`, `project_schedule_validate`, `project_schedule_create`, `project_schedule_update`, `project_schedule_active`, `project_schedule_delete` |
| Tasks | `global_task`, `project_task_start`, `project_task_list`, `project_tasks_list`, `project_task_history`, `project_task_get`, `project_task_confirm`, `project_task_reject`, `project_task_cancel`, `project_task_delete` |
| Task diagnostics | `project_task_stages`, `project_task_ansible_hosts`, `project_task_ansible_errors`, `project_task_logs`, `project_task_output_get`, `project_task_raw_output` |
| Views | `project_view_create`, `project_view_get`, `project_view_list`, `project_view_update`, `project_view_positions`, `project_view_templates`, `project_view_delete` |
| Inventories and hosts | `project_inventory_list`, `project_inventory_get`, `project_inventory_create`, `project_inventory_update`, `project_inventory_delete`, `project_host_config` |
| Repositories | `project_repository_list`, `project_repository_get`, `project_repository_create`, `project_repository_update`, `project_repository_delete`, `project_repository_branches`, `project_repository_playbooks` |
| Keys and secret stores | `project_key_list`, `project_key_get`, `project_key_create`, `project_key_update`, `project_key_delete`, `project_secret_storage` |
| Environments | `project_environment_list`, `project_environment_get`, `project_environment_create`, `project_environment_update`, `project_environment_delete`, `project_environment_sync` |
| Integrations | `project_integration_list`, `project_integration_get`, `project_integration_create`, `project_integration_update`, `project_integration_delete`, `project_integration_alias`, `integration_trigger` |
| Matchers | `project_integration_matcher_list`, `project_integration_matcher_get`, `project_integration_matcher_create`, `project_integration_matcher_update`, `project_integration_matcher_delete` |
| Extraction values | `project_integration_extraction_value_list`, `project_integration_extraction_value_get`, `project_integration_extraction_value_create`, `project_integration_extraction_value_update`, `project_integration_extraction_value_delete` |
| Extraction aliases | `project_integration_extraction_get`, `project_integration_extraction_create`, `project_integration_extraction_update`, `project_integration_extraction_delete` |
| Workflows | `project_workflow`, `project_workflow_permission`, `project_workflow_run` |
| Terraform | `project_terraform_alias`, `project_terraform_state`, `terraform_backend_info`, `terraform_backend` |
| Project audits | `project_health`, `project_member_audit`, `project_resource_duplicates`, `project_resource_unused`, `project_schedule_conflicts` |
| Task automation and reports | `project_template_run`, `project_task_retry`, `project_task_wait`, `project_task_summary`, `project_task_overdue`, `project_template_statistics` |
| Workflow reports | `project_workflow_graph`, `project_workflow_run_summary`, `project_workflow_run_wait`, `project_workflow_statistics` |

## Usage

Use `module_defaults` to set credentials once per play. The [api action group](meta/runtime.yml)
includes modules that accept both token and session authentication. For cookie
authentication, replace `api_token` with `session_cookie` in the group defaults.
Public endpoints, login, session checks, login verification, token creation,
OIDC exchanges, agent requests, webhook triggers, Terraform backend requests and metrics have their own authentication options.

```yaml
- name: Inspect project runners
  hosts: localhost
  connection: local
  gather_facts: false
  module_defaults:
    group/ebdruplab.semaphoreui.api:
      host: https://semaphore.example.org
      port: 443
      api_token: "{{ lookup('env', 'SEMAPHORE_API_TOKEN') }}"
  tasks:
    - name: List runners in the project
      ebdruplab.semaphoreui.project_runner:
        project_id: 42
        operation: list
      register: project_runners
      no_log: true
```

Related actions on one resource often share a module. For example, run
`ansible-doc ebdruplab.semaphoreui.project_runner` to see how to get, create,
update, disable or delete a runner and rotate its registration token. Use
`no_log: true` for tasks that receive secrets or return sensitive data.

### Finding a resource by name

Use `project_resource_lookup` to resolve an environment, integration, inventory, key,
repository, schedule, template or view name before an ID-based operation. Matches are
case-sensitive. A missing name returns `found: false`. Duplicate names fail.

```yaml
- name: Find the deployment template
  ebdruplab.semaphoreui.project_resource_lookup:
    host: https://semaphore.example.org
    port: 443
    api_token: "{{ semaphore_api_token }}"
    project_id: 42
    resource: template
    name: Deploy
  register: deployment
  failed_when: not deployment.found
```

Pass `"{{ deployment.resource_id }}"` to a task that needs the template ID.

### Completing a login with a second factor

After `login`, the server may still require a one-time passcode. Check the cookie
and complete the pending challenge before reusing that cookie in other modules.
Keep passcodes as strings so leading zeros survive YAML parsing.

```yaml
- name: Check the session returned by login
  ebdruplab.semaphoreui.login_status:
    host: https://semaphore.example.org
    port: 443
    session_cookie: "{{ login_result.session_cookie }}"
  register: session
  failed_when: session.state | default('unauthenticated') == 'unauthenticated'

- name: Complete the pending challenge
  ebdruplab.semaphoreui.login_verify:
    host: https://semaphore.example.org
    port: 443
    session_cookie: "{{ login_result.session_cookie }}"
    passcode: "{{ semaphore_passcode }}"
  when: session.state in ['totp_required', 'email_otp_required']
  no_log: true
```

Use `user_totp` to enable an authenticator and fetch its QR image. Save the
recovery code on first enrollment if the server provides one. Protect the
image, code and any profile results with `no_log: true`.
**Recovery removes the authenticator.** Use `login_verify` with
`operation: recover` and `recovery_code` only for account recovery, then
enroll a new authenticator.

To link an LDAP identity, use `user_ldap_link` with the account owner's
Semaphore session or token and LDAP credentials. Check mode previews the
link without sending the LDAP password. Use `user_identity` to list or unlink
identities. On servers that support provider selection, pass `method: ldap`
and the same `provider` to `login`. For a local account changing its own
password, pass `current_password` to `user_password_update`.

### Preventing duplicate resources

From 5.0.2, `project_inventory_create`, `project_repository_create`,
`project_template_create`, `project_key_create` and `project_view_create`
default to `state: present`. They match the exact, case-sensitive name
(view title) within the selected project. Supply a name for inventories.
One match returns its existing object and `changed: false`. Multiple matches
fail before any write. A matching key must have the requested type.

In 5.1.0, schedules and integrations also match by project and name.
Matchers and extraction values match by name within their integration.
Users match by username and must have the same email address. A repeat
creation leaves the password and grants alone. Use `project_user_update`
to change an existing membership. Role order does not matter.

These create modules only ensure existence. Use the corresponding update
module with the returned ID to change settings or rotate a key. Check mode
performs the lookup and previews a missing resource. Use `state: create` to
skip the lookup and request a new record on each run. Serialize concurrent
writers since Semaphore does not enforce unique names.

```yaml
- name: "Ensure the deployment view exists"
  ebdruplab.semaphoreui.project_view_create:
    host: https://semaphore.example.org
    port: 443
    api_token: "{{ semaphore_api_token }}"
    project_id: 42
    title: Deployments
    state: present
  register: deployment_view
```

The [migration check](examples/migration_4_to_5.yml) scans the six standard
resource types by default. Starting with 5.2.0, pass
`-e '{"semaphore_resources":["integration","schedule"]}'` to check just
integration and schedule names, including inactive schedules.

### Managing shared and project resources

For roles, runners, workflows, secret stores, host configurations and
permission grants, `operation: create` now defaults to `state: present`.
Use `state: create` to skip the lookup. Roles match by slug when supplied,
grants by role slug, hosts by host and optional type, and other resources by
name. Use `operation: update` to change existing settings. For roles and
runners you can set `update_method: POST` if a proxy blocks the default PUT.

Repeated deletions skip absent objects. Semaphore v2.18.12 with SQLite can
acknowledge a matcher deletion and still retain the rule. The integration
rule modules verify removal and fail if the rule remains.

Use `override_secret: false` for metadata-only access key changes.
Password changes, secret rotation, task submission, webhook triggers and
token generation are explicit actions. Guard them with a playbook condition
when they should run only once.

### Protocol-specific calls

- `login_oidc` starts a login or submits an unconsumed provider callback.
  The caller handles the interactive step. No redirects are followed.
- `runner_agent` uses runner credentials for registration, polling,
  progress reports and unregistration. Polling can consume cache requests
  and returns job counts only. Avoid polling a live agent's queue.
- `terraform_backend` supports explicit lock, update and unlock requests.
  Prefer Terraform for normal operations. For maintenance, use one unique
  lock ID, take a backup, and release a successfully acquired lock in an
  `always` block. Updates compare the full state, lineage and serial.

Use HTTPS and `no_log: true` for all three modules. See the module examples
in `ansible-doc` for their credentials and check-mode behavior.

### Preventing duplicate projects and variable groups

The project and project-environment create modules support an idempotent
resource lifecycle. With the default `state=present`, each module updates a
single match by name and creates a resource when there is no match. Use `state=create` only when an intentional duplicate is required.

Semaphore uses `demo` to populate sample resources at creation time. Both
`project_create` and `project_update` ignore it for existing projects.
To change only selected settings, pass those fields to `project_update`.
Semaphore preserves the project type on updates.
The `project_create` module applies its defaults for omitted settings.

For a safe rename, provide the stable Semaphore resource ID. A new name by
itself cannot distinguish a rename from a request to create a different
resource.

```yaml
- name: Rename a project without creating another project
  ebdruplab.semaphoreui.project_create:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    state: present
    id: 42
    name: "Production Automation"

- name: Create a duplicate project deliberately
  ebdruplab.semaphoreui.project_create:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    state: create
    name: "Temporary Test Project"
```

The same `state` and `id` pattern is available in
`project_environment_create`. It compares JSON by content and adds missing
secrets by name and type. Semaphore does not expose stored secret values.
To rotate a secret, pass it to `project_environment_update`. Each explicit
rotation reports a change.


### Example Playbook – Logging in, Creating a Project, and Uploading a Key

This example shows how to authenticate with Semaphore UI, create a project, and upload an SSH key. It uses a session-based login flow and demonstrates secure credential handling using **Ansible Vault**.

```yaml
---
- name: "Provision Semaphore UI project with key"
  hosts: localhost
  gather_facts: false

  vars:
    semaphore_host: "http://semaphore.local"
    semaphore_port: 3000

    # It's highly recommended to store sensitive variables in Ansible Vault
    semaphore_username: "{{ vault_semaphore_username }}"
    semaphore_password: "{{ vault_semaphore_password }}"
    ssh_key_private: "{{ vault_ssh_key_private }}"
    ssh_key_name: "Ansible Deploy Key"

  tasks:
    - name: "Log in to Semaphore"
      ebdruplab.semaphoreui.login:
        host: "{{ semaphore_host }}"
        port: "{{ semaphore_port }}"
        username: "{{ semaphore_username }}"
        password: "{{ semaphore_password }}"
      register: login_result

    - name: "Create a project"
      ebdruplab.semaphoreui.project_create:
        host: "{{ semaphore_host }}"
        port: "{{ semaphore_port }}"
        session_cookie: "{{ login_result.session_cookie }}"
        name: "Automated Project"
        alert: false
        alert_chat: "OpsRoom"
        max_parallel_tasks: 3
        demo: false
      register: project_result

    - name: "Upload SSH key to the project"
      ebdruplab.semaphoreui.project_key_create:
        host: "{{ semaphore_host }}"
        port: "{{ semaphore_port }}"
        session_cookie: "{{ login_result.session_cookie }}"
        project_id: "{{ project_result.project.id }}"
        name: "{{ ssh_key_name }}"
        type: "ssh"
        ssh:
          login: "git"
          private_key: "{{ ssh_key_private }}"
---
- name: "Provision Semaphore UI project with repo and template - ebdruplab_example"
  hosts: localhost
  gather_facts: false

  vars:
    semaphore_host: "http://localhost"
    semaphore_port: 3000
    # Use Ansible Vault for these
    semaphore_username: "{{ vault_semaphore_username }}"
    semaphore_password: "{{ vault_semaphore_password }}"
    ssh_private_key: "{{ vault_ssh_private_key }}"
    project_name: "ebdruplab_example_project"
    repo_name: "ebdruplab_example_repo"
    template_name: "ebdruplab_example_template"

  tasks:
    - name: "Login to Semaphore"
      ebdruplab.semaphoreui.login:
        host: "{{ semaphore_host }}"
        port: "{{ semaphore_port }}"
        username: "{{ semaphore_username }}"
        password: "{{ semaphore_password }}"
      register: login_result

    - name: "Create project"
      ebdruplab.semaphoreui.project_create:
        host: "{{ semaphore_host }}"
        port: "{{ semaphore_port }}"
        session_cookie: "{{ login_result.session_cookie }}"
        name: "{{ project_name }}"
        alert: false
        alert_chat: "ebdruplab"
        max_parallel_tasks: 1
        demo: false
      register: created_project

    - name: "Create SSH key"
      ebdruplab.semaphoreui.project_key_create:
        host: "{{ semaphore_host }}"
        port: "{{ semaphore_port }}"
        session_cookie: "{{ login_result.session_cookie }}"
        project_id: "{{ created_project.project.id }}"
        name: "ebdruplab_example_key"
        type: "ssh"
        ssh:
          login: "git"
          private_key: "{{ ssh_private_key }}"
      register: created_key

    - name: "Create repository"
      ebdruplab.semaphoreui.project_repository_create:
        host: "{{ semaphore_host }}"
        port: "{{ semaphore_port }}"
        session_cookie: "{{ login_result.session_cookie }}"
        project_id: "{{ created_project.project.id }}"
        repository:
          name: "{{ repo_name }}"
          git_url: "git@github.com/Ebdruplab/ansible-semaphore_ebdruplab_examples.git"
          git_branch: "main"
          ssh_key_id: "{{ created_key.key.id }}"
      register: created_repo

    - name: "Create static inventory"
      ebdruplab.semaphoreui.project_inventory_create:
        host: "{{ semaphore_host }}"
        port: "{{ semaphore_port }}"
        session_cookie: "{{ login_result.session_cookie }}"
        project_id: "{{ created_project.project.id }}"
        inventory:
          name: "ebdruplab_example_inventory"
          type: "static"
          inventory: "localhost ansible_connection=local"
      register: created_inventory

    - name: "Create template"
      ebdruplab.semaphoreui.project_template_create:
        host: "{{ semaphore_host }}"
        port: "{{ semaphore_port }}"
        session_cookie: "{{ login_result.session_cookie }}"
        project_id: "{{ created_project.project.id }}"
        template:
          name: "{{ template_name }}"
          app: "ansible"
          playbook: "playbooks/pb-semaphore-example.yml"
          inventory_id: "{{ created_inventory.inventory.id }}"
          repository_id: "{{ created_repo.repository.id }}"
          environment_id: null
          type: "job"
          allow_override_args_in_task: false
          survey_vars: []

    - name: "Logout of Semaphore"
      ebdruplab.semaphoreui.logout:
        host: "{{ semaphore_host }}"
        port: "{{ semaphore_port }}"
        session_cookie: "{{ login_result.session_cookie }}"
```

### Protect Your Credentials

I **strongly recommend** using [Ansible Vault](https://docs.ansible.com/ansible/latest/vault_guide/index.html) to encrypt your sensitive variables such as:

* Semaphore `username` and `password`
* SSH private keys
* API tokens

#### Encrypt your secrets with:

```bash
ansible-vault encrypt_string 'changeme' --name 'vault_semaphore_password'
```

Or store them in a `vault.yml` file:

```yaml
vault_semaphore_username: admin
vault_semaphore_password: changeme
vault_ssh_key_private: |
  -----BEGIN OPENSSH PRIVATE KEY-----
  ...
```

And then load them into your playbook:

```yaml
vars_files:
  - vault.yml
```
