#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: global_role
short_description: Manage instance-wide roles
version_added: "5.0.0"
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - "List, fetch, create, update or delete records at C(/global-roles)."
  - "Create reuses a matching record by default. Update writes only changed fields into the current configuration. Delete skips absent records."
  - "Requires global role support. Get permission bits from M(ebdruplab.semaphoreui.global_permissions)."
  - "Required parameters by operation are listed below."
  - "For C(get), C(delete) supply O(role_id)."
  - "For C(create) supply O(role)."
  - "For C(update) supply O(role_id), O(role)."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  state:
    description:
      - For C(operation=create), reuse a single match by slug, or by name when the slug is omitted. Multiple matches fail.
      - Use C(create) to explicitly request a new record each time.
    type: str
    choices: [present, create]
    default: present
    version_added: "5.1.0"
  update_method:
    description: HTTP method for C(operation=update). Both methods use the same comparison and payload.
    type: str
    choices: [PUT, POST]
    default: PUT
    version_added: "5.1.0"
  operation:
    description: "Operation to perform."
    type: str
    required: true
    choices: ["list", "get", "create", "update", "delete"]
  role_id:
    description: "ID of the role."
    type: int
  role:
    description: "API fields for create or update. Supported fields include C(slug), C(name), C(permissions)."
    type: dict
"""

EXAMPLES = r"""
- name: Manage instance-wide roles
  ebdruplab.semaphoreui.global_role:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    operation: list
  register: global_role_result

- name: Manage instance-wide roles
  ebdruplab.semaphoreui.global_role:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    operation: create
    role:
      name: Auditors
      slug: auditors
      permissions: 8
  register: global_role_result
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
            state=dict(type="str", choices=["present", "create"], default="present"),
            update_method=dict(type="str", choices=["PUT", "POST"], default="PUT"),
            operation=dict(type="str", required=True, choices=["list", "get", "create", "update", "delete"]),
            role_id=dict(type="int"),
            role=dict(type="dict"),
        ),
        required_if=[
            ["operation", "get", ["role_id"]],
            ["operation", "delete", ["role_id"]],
            ["operation", "create", ["role"]],
            ["operation", "update", ["role_id", "role"]],
        ],
    )
    api.resource(
        "/global-roles",
        "role_id",
        "role",
        "roles",
        fields=["slug", "name", "permissions"],
    )


if __name__ == "__main__":
    main()
