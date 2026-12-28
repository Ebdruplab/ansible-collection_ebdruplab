#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_secret_storage
short_description: Manage project secret stores and trigger synchronization
version_added: "5.0.0"
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - "List, fetch, create, update or delete records at C(/project/{project_id}/secret_storages)."
  - "Create reuses a matching record by default. Update writes only changed fields into the current configuration. Delete skips absent records."
  - "Provider support depends on the subscription. Supply provider settings as a complete C(params) object. A write-only secret can cause repeated updates."
  - "Use C(no_log=true) on tasks handling sensitive data, including registered results."
  - "Required parameters by operation are listed below."
  - "For C(get), C(delete), C(sync) supply O(storage_id)."
  - "For C(create) supply O(storage)."
  - "For C(update) supply O(storage_id), O(storage)."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: "ID of the project."
    type: int
    required: true
  state:
    description:
      - For C(operation=create), reuse a single match by name. Multiple matches fail.
      - Use C(create) to explicitly request a new record each time.
    type: str
    choices: [present, create]
    default: present
    version_added: "5.1.0"
  operation:
    description: "Operation to perform."
    type: str
    required: true
    choices: ["list", "get", "create", "update", "delete", "sync"]
  storage_id:
    description: "ID of the storage."
    type: int
  storage:
    description: "API fields for create or update. Supported fields include C(name), C(type), C(params), C(readonly), C(sync_enabled), C(sync_interval), C(sync_paths), C(source_storage_type), C(secret)."
    type: dict
"""

EXAMPLES = r"""
- name: Manage project secret stores and trigger synchronization
  ebdruplab.semaphoreui.project_secret_storage:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    operation: list
  register: project_secret_storage_result
  no_log: true

- name: Manage project secret stores and trigger synchronization
  ebdruplab.semaphoreui.project_secret_storage:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    operation: create
    storage:
      name: Team vault
      type: vault
      params: '{{ semaphore_vault_params }}'
      secret: '{{ semaphore_vault_secret }}'
  register: project_secret_storage_result
  no_log: true
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
storages:
  description: "Semaphore storages."
  type: list
  returned: when the API returns this result
storage:
  description: "Semaphore storage."
  type: dict
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            state=dict(type="str", choices=["present", "create"], default="present"),
            operation=dict(
                type="str", required=True, choices=["list", "get", "create", "update", "delete", "sync"]
            ),
            storage_id=dict(type="int"),
            storage=dict(type="dict", no_log=True),
        ),
        sensitive=True,
        required_if=[
            ["operation", "get", ["storage_id"]],
            ["operation", "delete", ["storage_id"]],
            ["operation", "sync", ["storage_id"]],
            ["operation", "create", ["storage"]],
            ["operation", "update", ["storage_id", "storage"]],
        ],
    )
    if api.params["operation"] == "sync":
        body = {"project_id": api.params["project_id"], "id": api.params["storage_id"]}
        api.write("POST", "/project/{project_id}/secret_storages/{storage_id}/sync", body=body)
    api.resource(
        "/project/{project_id}/secret_storages",
        "storage_id",
        "storage",
        "storages",
        fields=[
            "name",
            "type",
            "params",
            "readonly",
            "sync_enabled",
            "sync_interval",
            "sync_paths",
            "source_storage_type",
            "secret",
        ],
        parent_ids=["project_id"],
    )


if __name__ == "__main__":
    main()
