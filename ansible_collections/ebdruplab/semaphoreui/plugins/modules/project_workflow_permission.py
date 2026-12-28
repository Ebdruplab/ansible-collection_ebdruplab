#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_workflow_permission
short_description: Manage role grants on a workflow
version_added: "5.0.0"
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - "List, fetch, create, update or delete records at C(/project/{project_id}/workflows/{workflow_id}/perms)."
  - "Create reuses a matching record by default. Update writes only changed fields into the current configuration. Delete skips absent records."
  - "Use C(role_slug) and the C(permissions) bit mask when creating a grant. Updates only change the mask. Grant support depends on edition."
  - "Required parameters by operation are listed below."
  - "For C(get), C(delete) supply O(perm_id)."
  - "For C(create) supply O(permission)."
  - "For C(update) supply O(perm_id), O(permission)."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: "ID of the project."
    type: int
    required: true
  workflow_id:
    description: "ID of the workflow."
    type: int
    required: true
  state:
    description:
      - For C(operation=create), reuse a single match by role slug. Multiple matches fail.
      - Use C(create) to explicitly request a new record each time.
    type: str
    choices: [present, create]
    default: present
    version_added: "5.1.0"
  operation:
    description: "Operation to perform."
    type: str
    required: true
    choices: ["list", "get", "create", "update", "delete"]
  perm_id:
    description: "ID of the perm."
    type: int
  permission:
    description: "API fields for create or update. Supported fields include C(role_slug), C(permissions)."
    type: dict
"""

EXAMPLES = r"""
- name: Manage role grants on a workflow
  ebdruplab.semaphoreui.project_workflow_permission:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    workflow_id: 1
    operation: list
  register: project_workflow_permission_result

- name: Manage role grants on a workflow
  ebdruplab.semaphoreui.project_workflow_permission:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    workflow_id: 1
    operation: create
    permission:
      role_slug: guest
      permissions: 128
  register: project_workflow_permission_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
permissions:
  description: "Semaphore permissions."
  type: list
  returned: when the API returns this result
permission:
  description: "Semaphore permission."
  type: dict
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            workflow_id=dict(type="int", required=True),
            state=dict(type="str", choices=["present", "create"], default="present"),
            operation=dict(type="str", required=True, choices=["list", "get", "create", "update", "delete"]),
            perm_id=dict(type="int"),
            permission=dict(type="dict"),
        ),
        required_if=[
            ["operation", "get", ["perm_id"]],
            ["operation", "delete", ["perm_id"]],
            ["operation", "create", ["permission"]],
            ["operation", "update", ["perm_id", "permission"]],
        ],
    )
    if api.params["operation"] in ("create", "update"):
        grant = api.params["permission"]
        if type(grant.get("permissions")) is not int or grant["permissions"] < 0:
            api.module.fail_json(msg="Supply a non-negative integer permissions mask.")
        if api.params["operation"] == "create" and not grant.get("role_slug"):
            api.module.fail_json(msg="Supply role_slug when creating a grant.")
        if api.params["operation"] == "update" and "role_slug" in grant:
            api.module.fail_json(msg="Only the permissions mask can be updated.")
    api.resource(
        "/project/{project_id}/workflows/{workflow_id}/perms",
        "perm_id",
        "permission",
        "permissions",
        match_fields=("role_slug",),
        fields=["role_slug", "permissions"],
        parent_ids=["project_id", "workflow_id"],
    )


if __name__ == "__main__":
    main()
