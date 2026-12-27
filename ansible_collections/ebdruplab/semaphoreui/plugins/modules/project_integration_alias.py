#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_integration_alias
short_description: Manage project-wide or per-integration webhook aliases
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "Omit O(integration_id) for project-wide aliases. Each create generates a new secret URL."
  - "Use C(no_log=true) on tasks handling sensitive data, including registered results."
  - "Required parameters by operation are listed below."
  - "For C(delete) supply O(alias_id)."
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
    choices: ["list", "create", "delete"]
  integration_id:
    description: "ID of the integration."
    type: int
  alias_id:
    description: "ID of the alias."
    type: int
"""

EXAMPLES = r"""
- name: Manage project-wide or per-integration webhook aliases
  ebdruplab.semaphoreui.project_integration_alias:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    operation: list
  register: project_integration_alias_result
  no_log: true

- name: Manage project-wide or per-integration webhook aliases
  ebdruplab.semaphoreui.project_integration_alias:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    operation: create
    integration_id: 3
  register: project_integration_alias_result
  no_log: true
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
aliases:
  description: "Semaphore aliases."
  type: list
  returned: when the API returns this result
alias:
  description: "Semaphore alias."
  type: dict
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            operation=dict(type="str", required=True, choices=["list", "create", "delete"]),
            integration_id=dict(type="int"),
            alias_id=dict(type="int"),
        ),
        sensitive=True,
        required_if=[
            ["operation", "delete", ["alias_id"]],
        ],
    )
    p = api.params
    path = "/project/{project_id}/integrations/aliases"
    if p["integration_id"] is not None:
        path = "/project/{project_id}/integrations/{integration_id}/aliases"
    if p["operation"] == "list":
        api.read(path, "aliases", list)
    elif p["operation"] == "create":
        api.write("POST", path, key="alias")
    else:
        aliases, _, _ = api.fetch(path, list)
        found = any(alias["id"] == p["alias_id"] for alias in aliases)
        api.write("DELETE", path + "/{alias_id}", changed=found)


if __name__ == "__main__":
    main()
