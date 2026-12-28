# Semaphore UI API coverage

The 5.1.0 collection has **176 modules** covering **269 of 269 HTTP operations**
under `/api` in Semaphore UI v2.20.26. The [module list](../README.md#included-modules)
groups them by area.

| Scope | Registered | Directly exposed | Missing |
|---|---:|---:|---:|
| `/api/project/{project_id}` and its children | 171 | 171 | 0 |
| Other `/api` routes, including `/projects` | 98 | 98 | 0 |
| Total | 269 | 269 | 0 |

## Choosing a module

- Use [login_status](../plugins/modules/login_status.py) to check a session
  after `login`. [login_verify](../plugins/modules/login_verify.py) submits a
  passcode for a pending challenge. Explicit recovery consumes the recovery
  code and removes the authenticator. [user_totp](../plugins/modules/user_totp.py)
  manages enrollment and QR retrieval. [user_ldap_link](../plugins/modules/user_ldap_link.py)
  links a directory identity to the current account.
- Look up templates, users and members with `project_template_get`, `user_get`
  and `project_user_get`. Integration matcher and extraction getters keep
  returning lists when their item ID is omitted.
- Use `project_task_history` for project or template history. For recent tasks,
  pass `count` and use `next_before` as the next request's `before` cursor when
  available. Older servers may omit pagination headers.
- Use `project_resource_lookup` for the ID of a uniquely named project resource.
  Use `terraform_backend_info` with an alias and HTTP Basic credentials to read
  the stored state serial and format version over HTTPS. This downloads the
  state but excludes its contents from the result.
- Use `project_refs` before deleting resources. Use `project_schedule_validate`
  to check cron syntax and `project_schedule_active` to toggle a schedule.
- `project_task_cancel` now posts to `/tasks/{task_id}/stop`, `events` with
  `last_only=true` calls `/api/events/last`, and `websocket_status` verifies an
  authenticated WebSocket upgrade on `/api/ws`.

## Protocol coverage

The [v2.20.26 router](https://github.com/semaphoreui/semaphore/blob/v2.20.26/api/router.go) registers both PUT and POST updates for five role and runner routes.
Use `update_method: POST` for those aliases. Both methods check for changes.
The [protocol modules](../README.md#protocol-specific-calls) expose the
remaining OIDC, agent and Terraform backend calls. Route coverage measures
method and path support. It does not imply a full browser, runner or Terraform
client, or live validation of every edition-specific operation.

## Gaps in higher-level workflows

- The member write modules accept role slugs through `user.roles`. The
  [backup](../roles/project_backup/tasks/normalize.yml) and
  [deploy](../roles/project_deploy/tasks/project_user.yml) roles still use
  a single role. Review grants before restoring users with multiple roles.
- The [backup role](../roles/project_backup/tasks/fetch.yml) and
  [deploy role](../roles/project_deploy/tasks/integrations.yml) handle
  extraction values. They still need support for matcher rules and aliases.
  Creating a webhook alias generates a new URL.
- [Project deployment](../roles/project_deploy/tasks/project.yml) selects
  an existing ID on forced update without applying project metadata. Forced
  creation still uses the default `state=present`.
- [Create-if-missing operations](../README.md#preventing-duplicate-resources)
  use read-before-write checks. Concurrent writers can still create duplicate
  names. Issuing a token or generating an alias always requests a new value.

## How to read the inventory

The route lists came from disposable SQLite containers running
`semaphoreui/semaphore:v2.18.12` and `semaphoreui/semaphore:v2.20.26`.
To repeat the comparison, start each with `DEBUG=1` and group the startup
`ROUTE` and `Methods` entries by path. Count unique method and path pairs
under `/api`, excluding HEAD and OPTIONS. Ignore trailing slashes, query
strings and path parameter names. The [bundled Swagger file](https://github.com/semaphoreui/semaphore/blob/v2.20.26/api-docs.yml)
omits some runtime routes, including workflows and host configurations.

Compare the method and URL in each [module](../plugins/modules) with these
pairs. Count a route once even when several modules expose it. Exclude reads
performed only inside writes. A match indicates route coverage. Payloads,
permissions and edition restrictions can vary. The [offline tests](../tests/unit)
check request behavior, including gated APIs. The [release smoke test](../tests/scripts/run_release_smoke_test.sh)
exercises a subset against a running server.

**Bold** methods mark the 46 operations added since v2.18.12. The collection
exposes all 46. A dash means the column is empty.

### Instance, account and public endpoints

Paths are relative to `/api`.

| Path | Method and module | Missing methods |
|---|---|---|
| `/admin/info` | GET `admin_info` | — |
| `/apps` | GET `apps_list` | — |
| `/apps/{app_id}` | GET `app`<br>POST `app`<br>PUT `app`<br>DELETE `app` | — |
| `/apps/{app_id}/active` | POST `app` | — |
| `/audit/events` | **GET** `audit_events` | — |
| `/audit/events/export` | **GET** `audit_events` | — |
| `/auth/login` | GET `login_info`<br>POST `login` | — |
| `/auth/logout` | POST `logout` | — |
| `/auth/oidc/{provider}/login` | GET `login_oidc`<br>**POST** `login_oidc` | — |
| `/auth/oidc/{provider}/redirect` | GET `login_oidc` | — |
| `/auth/oidc/{provider}/redirect/{redirect_path:.*}` | GET `login_oidc` | — |
| `/auth/recovery` | POST `login_verify` | — |
| `/auth/verify` | POST `login_verify` | — |
| `/cache` | DELETE `cache_clear` | — |
| `/cluster` | GET `cluster_info` | — |
| `/cluster/tasks` | GET `cluster_tasks`<br>DELETE `cluster_tasks` | — |
| `/events` | GET `events` | — |
| `/events/last` | GET `events`, `events_last` | — |
| `/global-roles` | **GET** `global_role`<br>**POST** `global_role` | — |
| `/global-roles/permissions` | **GET** `global_permissions` | — |
| `/global-roles/{role_id}` | **GET** `global_role`<br>**PUT** `global_role`<br>**DELETE** `global_role`<br>**POST** `global_role` | — |
| `/info` | GET `info` | — |
| `/integrations/{integration_alias}` | GET `integration_trigger`<br>POST `integration_trigger` | — |
| `/internal/runners` | GET `runner_agent`<br>POST `runner_agent`<br>PUT `runner_agent`<br>DELETE `runner_agent` | — |
| `/metrics` | **GET** `metrics` | — |
| `/options` | GET `system_options`<br>POST `system_options` | — |
| `/ping` | GET `ping` | — |
| `/projects` | GET `project_list`<br>POST `project_create` | — |
| `/projects/restore` | POST `project_restore` | — |
| `/role_mappings` | **GET** `role_mapping`<br>**POST** `role_mapping` | — |
| `/role_mappings/{mapping_id}` | **DELETE** `role_mapping` | — |
| `/roles` | GET `role_manage`<br>POST `role_manage` | — |
| `/roles/{role_slug}` | GET `role_manage`<br>PUT `role_manage`<br>DELETE `role_manage`<br>POST `role_manage` | — |
| `/runner_tags` | GET `runner_tags` | — |
| `/runners` | GET `runner`<br>POST `runner` | — |
| `/runners/{runner_id}` | GET `runner`<br>PUT `runner`<br>DELETE `runner`<br>POST `runner` | — |
| `/runners/{runner_id}/active` | POST `runner` | — |
| `/runners/{runner_id}/cache` | DELETE `runner` | — |
| `/runners/{runner_id}/registration-token` | POST `runner` | — |
| `/subscription` | GET `subscription`<br>POST `subscription`<br>DELETE `subscription` | — |
| `/subscription/refresh` | POST `subscription` | — |
| `/tasks` | GET `global_task` | — |
| `/tasks/{task_id}` | GET `global_task`<br>DELETE `global_task` | — |
| `/terraform/{alias}` | GET `terraform_backend_info`<br>POST `terraform_backend`<br>LOCK `terraform_backend`<br>UNLOCK `terraform_backend` | — |
| `/user` | GET `login_status`, `user_get` | — |
| `/user/identities/ldap` | **POST** `user_ldap_link` | — |
| `/user/options` | GET `user_options`<br>POST `user_options` | — |
| `/user/tokens` | GET `user_token_get`<br>POST `user_token_create` | — |
| `/user/tokens/{token_id}` | DELETE `user_token_delete` | — |
| `/users` | GET `user_list`<br>POST `user_create` | — |
| `/users/{user_id}` | GET `user_get`<br>PUT `user_update`<br>DELETE `user_delete` | — |
| `/users/{user_id}/2fas/totp` | POST `user_totp` | — |
| `/users/{user_id}/2fas/totp/{totp_id}` | DELETE `user_totp` | — |
| `/users/{user_id}/2fas/totp/{totp_id}/qr` | GET `user_totp` | — |
| `/users/{user_id}/global-permissions` | **GET** `user_global_permissions` | — |
| `/users/{user_id}/global-roles` | **GET** `user_global_role`<br>**POST** `user_global_role` | — |
| `/users/{user_id}/global-roles/{assignment_id}` | **DELETE** `user_global_role` | — |
| `/users/{user_id}/identities` | **GET** `user_identity` | — |
| `/users/{user_id}/identities/{type}/{provider}` | **DELETE** `user_identity` | — |
| `/users/{user_id}/password` | POST `user_password_update` | — |
| `/ws` | GET `websocket_status` | — |

### Project endpoints

Paths are relative to `/api/project/{project_id}`.

| Path | Method and module | Missing methods |
|---|---|---|
| `/` | GET `project_get`<br>PUT `project_update`<br>DELETE `project_delete` | — |
| `/backup` | GET `project_backup` | — |
| `/cache` | DELETE `project_cache_clear` | — |
| `/environment` | GET `project_environment_list`, `project_resource_lookup`, `project_health`, `project_resource_duplicates`, `project_resource_unused`<br>POST `project_environment_create` | — |
| `/environment/{environment_id}` | GET `project_environment_get`<br>PUT `project_environment_update`<br>DELETE `project_environment_delete` | — |
| `/environment/{environment_id}/refs` | GET `project_refs`, `project_resource_unused` | — |
| `/environment/{environment_id}/sync` | POST `project_environment_sync` | — |
| `/events` | GET `project_events` | — |
| `/events/last` | GET `project_events_last` | — |
| `/host_configs` | **GET** `project_host_config`<br>**POST** `project_host_config` | — |
| `/host_configs/{host_config_id}` | **GET** `project_host_config`<br>**PUT** `project_host_config`<br>**DELETE** `project_host_config` | — |
| `/integrations` | GET `project_integration_list`, `project_resource_lookup`, `project_health`<br>POST `project_integration_create` | — |
| `/integrations/aliases` | GET `project_integration_alias`<br>POST `project_integration_alias` | — |
| `/integrations/aliases/{alias_id}` | DELETE `project_integration_alias` | — |
| `/integrations/{integration_id}` | GET `project_integration_get`<br>PUT `project_integration_update`<br>DELETE `project_integration_delete` | — |
| `/integrations/{integration_id}/aliases` | GET `project_integration_alias`<br>POST `project_integration_alias` | — |
| `/integrations/{integration_id}/aliases/{alias_id}` | DELETE `project_integration_alias` | — |
| `/integrations/{integration_id}/matchers` | GET `project_integration_matcher_get`, `project_integration_matcher_list`<br>POST `project_integration_matcher_create` | — |
| `/integrations/{integration_id}/matchers/{matcher_id}` | GET `project_integration_matcher_get`<br>PUT `project_integration_matcher_update`<br>DELETE `project_integration_matcher_delete` | — |
| `/integrations/{integration_id}/matchers/{matcher_id}/refs` | GET `project_refs` | — |
| `/integrations/{integration_id}/refs` | GET `project_refs` | — |
| `/integrations/{integration_id}/values` | GET `project_integration_extraction_get`, `project_integration_extraction_value_get`, `project_integration_extraction_value_list`<br>POST `project_integration_extraction_create`, `project_integration_extraction_value_create` | — |
| `/integrations/{integration_id}/values/{value_id}` | GET `project_integration_extraction_get`, `project_integration_extraction_value_get`<br>PUT `project_integration_extraction_update`, `project_integration_extraction_value_update`<br>DELETE `project_integration_extraction_delete`, `project_integration_extraction_value_delete` | — |
| `/integrations/{integration_id}/values/{value_id}/refs` | GET `project_refs` | — |
| `/inventory` | GET `project_inventory_list`, `project_resource_lookup`, `project_health`, `project_resource_duplicates`, `project_resource_unused`<br>POST `project_inventory_create` | — |
| `/inventory/{inventory_id}` | GET `project_inventory_get`<br>PUT `project_inventory_update`<br>DELETE `project_inventory_delete` | — |
| `/inventory/{inventory_id}/refs` | GET `project_refs`, `project_resource_unused` | — |
| `/inventory/{inventory_id}/terraform/aliases` | GET `project_terraform_alias`<br>POST `project_terraform_alias` | — |
| `/inventory/{inventory_id}/terraform/aliases/{alias_id}` | GET `project_terraform_alias`<br>PUT `project_terraform_alias`<br>DELETE `project_terraform_alias` | — |
| `/inventory/{inventory_id}/terraform/states` | GET `project_terraform_state` | — |
| `/inventory/{inventory_id}/terraform/states/latest` | GET `project_terraform_state` | — |
| `/inventory/{inventory_id}/terraform/states/{state_id}` | GET `project_terraform_state`<br>DELETE `project_terraform_state` | — |
| `/keys` | GET `project_key_list`, `project_resource_lookup`, `project_health`, `project_resource_duplicates`, `project_resource_unused`<br>POST `project_key_create` | — |
| `/keys/{key_id}` | GET `project_key_get`<br>PUT `project_key_update`<br>DELETE `project_key_delete` | — |
| `/keys/{key_id}/refs` | GET `project_refs`, `project_resource_unused` | — |
| `/me` | DELETE `project_leave` | — |
| `/notifications/test` | POST `project_notification_test` | — |
| `/repositories` | GET `project_repository_list`, `project_resource_lookup`, `project_health`, `project_resource_duplicates`, `project_resource_unused`<br>POST `project_repository_create` | — |
| `/repositories/{repository_id}` | GET `project_repository_get`<br>PUT `project_repository_update`<br>DELETE `project_repository_delete` | — |
| `/repositories/{repository_id}/branches` | GET `project_repository_branches` | — |
| `/repositories/{repository_id}/playbooks` | **GET** `project_repository_playbooks` | — |
| `/repositories/{repository_id}/refs` | GET `project_refs`, `project_resource_unused` | — |
| `/role` | GET `project_role` | — |
| `/roles` | GET `project_role_manage`<br>POST `project_role_manage` | — |
| `/roles/all` | GET `project_role_list` | — |
| `/roles/{role_slug}` | GET `project_role_manage`<br>PUT `project_role_manage`<br>DELETE `project_role_manage`<br>POST `project_role_manage` | — |
| `/runner_tags` | GET `project_runner_tags` | — |
| `/runners` | GET `project_runner`<br>POST `project_runner` | — |
| `/runners/{runner_id}` | GET `project_runner`<br>PUT `project_runner`<br>DELETE `project_runner`<br>POST `project_runner` | — |
| `/runners/{runner_id}/active` | POST `project_runner` | — |
| `/runners/{runner_id}/cache` | DELETE `project_runner` | — |
| `/runners/{runner_id}/registration-token` | POST `project_runner` | — |
| `/schedules` | GET `project_schedule_list`, `project_resource_lookup`, `project_health`, `project_schedule_conflicts`<br>POST `project_schedule_create` | — |
| `/schedules/validate` | POST `project_schedule_validate` | — |
| `/schedules/{schedule_id}` | GET `project_schedule_get`<br>PUT `project_schedule_update`<br>DELETE `project_schedule_delete` | — |
| `/schedules/{schedule_id}/active` | PUT `project_schedule_active` | — |
| `/secret_storages` | GET `project_secret_storage`<br>POST `project_secret_storage` | — |
| `/secret_storages/{storage_id}` | GET `project_secret_storage`<br>PUT `project_secret_storage`<br>DELETE `project_secret_storage` | — |
| `/secret_storages/{storage_id}/refs` | GET `project_refs` | — |
| `/secret_storages/{storage_id}/sync` | POST `project_secret_storage` | — |
| `/stats` | GET `project_stats` | — |
| `/tasks` | GET `project_task_history`, `project_task_list`, `project_tasks_list`<br>POST `project_task_start`, `project_template_run`, `project_task_retry` | — |
| `/tasks/last` | GET `project_task_history`, `project_task_overdue`, `project_task_summary`, `project_template_statistics` | — |
| `/tasks/{task_id}` | GET `project_task_get`, `project_task_wait`<br>DELETE `project_task_delete` | — |
| `/tasks/{task_id}/ansible/errors` | GET `project_task_ansible_errors` | — |
| `/tasks/{task_id}/ansible/hosts` | GET `project_task_ansible_hosts` | — |
| `/tasks/{task_id}/confirm` | POST `project_task_confirm` | — |
| `/tasks/{task_id}/output` | GET `project_task_logs`, `project_task_output_get` | — |
| `/tasks/{task_id}/raw_output` | GET `project_task_raw_output` | — |
| `/tasks/{task_id}/reject` | POST `project_task_reject` | — |
| `/tasks/{task_id}/stages` | GET `project_task_stages` | — |
| `/tasks/{task_id}/stop` | POST `project_task_cancel` | — |
| `/templates` | GET `project_template_list`, `project_resource_lookup`, `project_health`, `project_resource_duplicates`<br>POST `project_template_create` | — |
| `/templates/{template_id}` | GET `project_template_get`<br>PUT `project_template_update`<br>DELETE `project_template_delete` | — |
| `/templates/{template_id}/description` | PUT `project_template_description_update` | — |
| `/templates/{template_id}/inventory/{inventory_id}/attach` | POST `project_template_inventory` | — |
| `/templates/{template_id}/inventory/{inventory_id}/detach` | POST `project_template_inventory` | — |
| `/templates/{template_id}/inventory/{inventory_id}/set_default` | POST `project_template_inventory` | — |
| `/templates/{template_id}/perms` | GET `project_template_permission`<br>POST `project_template_permission` | — |
| `/templates/{template_id}/perms/{perm_id}` | GET `project_template_permission`<br>PUT `project_template_permission`<br>DELETE `project_template_permission` | — |
| `/templates/{template_id}/refs` | GET `project_refs` | — |
| `/templates/{template_id}/schedules` | GET `project_template_schedules` | — |
| `/templates/{template_id}/stats` | GET `project_stats` | — |
| `/templates/{template_id}/stop_all_tasks` | POST `project_template_stop_all_tasks` | — |
| `/templates/{template_id}/tasks` | GET `project_task_history` | — |
| `/templates/{template_id}/tasks/last` | GET `project_task_history`, `project_task_overdue`, `project_task_summary` | — |
| `/users` | GET `project_user_list`, `project_member_audit`<br>POST `project_user_create` | — |
| `/users/{user_id}` | GET `project_user_get`<br>PUT `project_user_update`<br>DELETE `project_user_delete` | — |
| `/views` | GET `project_view_list`, `project_resource_lookup`, `project_health`, `project_resource_duplicates`<br>POST `project_view_create` | — |
| `/views/positions` | POST `project_view_positions` | — |
| `/views/{view_id}` | GET `project_view_get`<br>PUT `project_view_update`<br>DELETE `project_view_delete` | — |
| `/views/{view_id}/templates` | GET `project_view_templates` | — |
| `/workflows` | **GET** `project_workflow`<br>**POST** `project_workflow` | — |
| `/workflows/{workflow_id}` | **GET** `project_workflow`, `project_workflow_graph`<br>**PUT** `project_workflow`<br>**DELETE** `project_workflow` | — |
| `/workflows/{workflow_id}/perms` | **GET** `project_workflow_permission`<br>**POST** `project_workflow_permission` | — |
| `/workflows/{workflow_id}/perms/{perm_id}` | **GET** `project_workflow_permission`<br>**PUT** `project_workflow_permission`<br>**DELETE** `project_workflow_permission` | — |
| `/workflows/{workflow_id}/revisions` | **GET** `project_workflow` | — |
| `/workflows/{workflow_id}/revisions/{revision_id}` | **GET** `project_workflow` | — |
| `/workflows/{workflow_id}/runs` | **GET** `project_workflow_run`, `project_workflow_statistics`<br>**POST** `project_workflow_run` | — |
| `/workflows/{workflow_id}/runs/{run_id}` | **GET** `project_workflow_run`, `project_workflow_run_summary`, `project_workflow_run_wait` | — |
| `/workflows/{workflow_id}/runs/{run_id}/approvals` | **GET** `project_workflow_run` | — |
| `/workflows/{workflow_id}/runs/{run_id}/approvals/{node_id}` | **POST** `project_workflow_run` | — |
| `/workflows/{workflow_id}/runs/{run_id}/artifacts` | **GET** `project_workflow_run` | — |
| `/workflows/{workflow_id}/runs/{run_id}/stop` | **POST** `project_workflow_run` | — |
