#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_role_manage
short_description: Manage project-specific roles
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "List, fetch, create, update or delete records at C(/project/{project_id}/roles)."
  - "Create issues a POST each time. Update reads the item and writes only when supplied fields differ. Delete requires the item identifier."
  - "Requires custom role support. For the built-in roles see M(ebdruplab.semaphoreui.project_role_list)."
  - "Required parameters by operation are listed below."
  - "For C(get), C(delete) supply O(role_slug)."
  - "For C(create) supply O(role)."
  - "For C(update) supply O(role_slug), O(role)."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: "ID of the project."
    type: int
    required: true
  operation:
    description: "Operation to perform."
    type: str
    required: true
    choices: ["list", "get", "create", "update", "delete"]
  role_slug:
    description: "Slug identifying the role."
    type: str
  role:
    description: "API fields for create or update. Supported fields include C(slug), C(name), C(permissions)."
    type: dict
"""

EXAMPLES = r"""
- name: Manage project-specific roles
  ebdruplab.semaphoreui.project_role_manage:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    operation: list
  register: project_role_manage_result

- name: Manage project-specific roles
  ebdruplab.semaphoreui.project_role_manage:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    operation: create
    role:
      name: Readers
      slug: readers
      permissions: 128
  register: project_role_manage_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
roles:
  description: "Semaphore roles."
  type: list
  returned: when the API returns this result
role:
  description: "Semaphore role."
  type: dict
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            operation=dict(type="str", required=True, choices=["list", "get", "create", "update", "delete"]),
            role_slug=dict(type="str"),
            role=dict(type="dict"),
        ),
        required_if=[
            ["operation", "get", ["role_slug"]],
            ["operation", "delete", ["role_slug"]],
            ["operation", "create", ["role"]],
            ["operation", "update", ["role_slug", "role"]],
        ],
    )
    api.resource(
        "/project/{project_id}/roles",
        "role_slug",
        "role",
        "roles",
        fields=["slug", "name", "permissions"],
        parent_ids=["project_id"],
    )


if __name__ == "__main__":
    main()
