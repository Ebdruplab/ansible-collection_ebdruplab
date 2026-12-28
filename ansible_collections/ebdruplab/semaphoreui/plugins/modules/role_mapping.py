#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: role_mapping
short_description: Manage identity provider group mappings to project roles
version_added: "5.0.0"
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - "Manage identity provider group mappings to project roles."
  - "Required parameters by operation are listed below."
  - "For C(create) supply O(provider), O(group), O(project_id), O(role)."
  - "For C(delete) supply O(mapping_id)."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  operation:
    description: "Operation to perform."
    type: str
    required: true
    choices: ["list", "create", "delete"]
  mapping_id:
    description: "ID of the mapping."
    type: int
  provider:
    description: "Identity provider name."
    type: str
  group:
    description: "Group on the identity provider."
    type: str
  project_id:
    description: "ID of the project."
    type: int
  role:
    description: "Project role slug."
    type: str
"""

EXAMPLES = r"""
- name: Manage identity provider group mappings to project roles
  ebdruplab.semaphoreui.role_mapping:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    operation: list
  register: role_mapping_result

- name: Manage identity provider group mappings to project roles
  ebdruplab.semaphoreui.role_mapping:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    operation: create
    provider: ldap
    group: operators
    project_id: 1
    role: guest
  register: role_mapping_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
mappings:
  description: "Semaphore mappings."
  type: list
  returned: when the API returns this result
mapping:
  description: "Semaphore mapping."
  type: dict
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            operation=dict(type="str", required=True, choices=["list", "create", "delete"]),
            mapping_id=dict(type="int"),
            provider=dict(type="str"),
            group=dict(type="str"),
            project_id=dict(type="int"),
            role=dict(type="str"),
        ),
        required_if=[
            ["operation", "create", ["provider", "group", "project_id", "role"]],
            ["operation", "delete", ["mapping_id"]],
        ],
    )
    p = api.params
    if p["operation"] == "list":
        api.read("/role_mappings", "mappings", list)
    elif p["operation"] == "create":
        body = {k: p[k] for k in ("provider", "group", "project_id", "role")}
        existing = api.lookup("/role_mappings", body)
        if existing is not None:
            api.module.exit_json(changed=False, status=200, mapping=existing)
        api.write("POST", "/role_mappings", body=body, key="mapping")
    else:
        existing = api.lookup("/role_mappings", {"id": p["mapping_id"]})
        api.delete("/role_mappings/{mapping_id}", present=existing is not None)


if __name__ == "__main__":
    main()
