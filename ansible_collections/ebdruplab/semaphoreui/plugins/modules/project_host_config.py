#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_host_config
short_description: Manage Git credential mappings in a project
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "List, fetch, create, update or delete records at C(/project/{project_id}/host_configs)."
  - "Create issues a POST each time. Update reads the item and writes only when supplied fields differ. Delete requires the item identifier."
  - "For C(type=host) supply an SSH hostname. For C(type=url) use a Git URL prefix. Requires the host configuration API introduced after v2.18.12."
  - "Required parameters by operation are listed below."
  - "For C(get), C(delete) supply O(host_config_id)."
  - "For C(create) supply O(host_config)."
  - "For C(update) supply O(host_config_id), O(host_config)."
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
  host_config_id:
    description: "ID of the host config."
    type: int
  host_config:
    description: "API fields for create or update. Supported fields include C(type), C(host), C(ssh_key_id)."
    type: dict
"""

EXAMPLES = r"""
- name: Manage Git credential mappings in a project
  ebdruplab.semaphoreui.project_host_config:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    operation: list
  register: project_host_config_result

- name: Manage Git credential mappings in a project
  ebdruplab.semaphoreui.project_host_config:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    operation: create
    host_config:
      type: host
      host: git.example.org
      ssh_key_id: 3
  register: project_host_config_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
host_configs:
  description: "Semaphore host configs."
  type: list
  returned: when the API returns this result
host_config:
  description: "Semaphore host config."
  type: dict
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            operation=dict(type="str", required=True, choices=["list", "get", "create", "update", "delete"]),
            host_config_id=dict(type="int"),
            host_config=dict(type="dict"),
        ),
        required_if=[
            ["operation", "get", ["host_config_id"]],
            ["operation", "delete", ["host_config_id"]],
            ["operation", "create", ["host_config"]],
            ["operation", "update", ["host_config_id", "host_config"]],
        ],
    )
    api.resource(
        "/project/{project_id}/host_configs",
        "host_config_id",
        "host_config",
        "host_configs",
        fields=["type", "host", "ssh_key_id"],
        parent_ids=["project_id"],
    )


if __name__ == "__main__":
    main()
