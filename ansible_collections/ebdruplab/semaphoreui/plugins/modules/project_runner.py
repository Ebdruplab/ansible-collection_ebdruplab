#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_runner
short_description: Manage project runners
version_added: "5.0.0"
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - "List, fetch, create, update or delete records at C(/project/{project_id}/runners)."
  - "Create reuses a matching record by default. Update writes only changed fields into the current configuration. Delete skips absent records."
  - "Use C(no_log=true) for creation and token rotation. These operations return credentials. Project runners require server support."
  - "Use C(no_log=true) on tasks handling sensitive data, including registered results."
  - "Required parameters by operation are listed below."
  - "For C(get), C(delete), C(clear_cache), C(rotate_token) supply O(runner_id)."
  - "For C(create) supply O(runner)."
  - "For C(update) supply O(runner_id), O(runner)."
  - "For C(set_active) supply O(runner_id), O(active)."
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
    choices: ["list", "get", "create", "update", "delete", "set_active", "clear_cache", "rotate_token"]
  runner_id:
    description: "ID of the runner."
    type: int
  runner:
    description: "API fields for create or update. Supported fields include C(name), C(active), C(is_default), C(webhook), C(max_parallel_tasks), C(tags)."
    type: dict
  active:
    description: "Desired availability for C(set_active)."
    type: bool
"""

EXAMPLES = r"""
- name: Manage project runners
  ebdruplab.semaphoreui.project_runner:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    operation: list
  register: project_runner_result
  no_log: true

- name: Manage project runners
  ebdruplab.semaphoreui.project_runner:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    operation: create
    runner:
      name: Build runner
      active: false
      max_parallel_tasks: 2
      tags:
      - build
  register: project_runner_result
  no_log: true
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
runners:
  description: "Semaphore runners."
  type: list
  returned: when the API returns this result
runner:
  description: "Semaphore runner."
  type: dict
  returned: when the API returns this result
registration:
  description: "Registration response containing the new token. Keep it private."
  type: dict
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            state=dict(type="str", choices=["present", "create"], default="present"),
            update_method=dict(type="str", choices=["PUT", "POST"], default="PUT"),
            operation=dict(
                type="str",
                required=True,
                choices=[
                    "list",
                    "get",
                    "create",
                    "update",
                    "delete",
                    "set_active",
                    "clear_cache",
                    "rotate_token",
                ],
            ),
            runner_id=dict(type="int"),
            runner=dict(type="dict", no_log=True),
            active=dict(type="bool"),
        ),
        sensitive=True,
        required_if=[
            ["operation", "get", ["runner_id"]],
            ["operation", "delete", ["runner_id"]],
            ["operation", "clear_cache", ["runner_id"]],
            ["operation", "rotate_token", ["runner_id"]],
            ["operation", "create", ["runner"]],
            ["operation", "update", ["runner_id", "runner"]],
            ["operation", "set_active", ["runner_id", "active"]],
        ],
    )
    path = "/project/{project_id}/runners/{runner_id}"
    op = api.params["operation"]
    if op == "set_active":
        api.set_field("POST", path + "/active", "active")
    elif op == "clear_cache":
        api.write("DELETE", path + "/cache")
    elif op == "rotate_token":
        api.write("POST", path + "/registration-token", key="registration")
    api.resource(
        "/project/{project_id}/runners",
        "runner_id",
        "runner",
        "runners",
        fields=["name", "active", "is_default", "webhook", "max_parallel_tasks", "tags"],
        parent_ids=["project_id"],
    )


if __name__ == "__main__":
    main()
