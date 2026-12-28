#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: user_global_role
short_description: List, assign or remove global roles for a user
version_added: "5.0.0"
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - "Requires global role support. Removal uses an assignment ID, not the role ID."
  - "Required parameters by operation are listed below."
  - "For C(assign) supply O(role_id)."
  - "For C(remove) supply O(assignment_id)."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  user_id:
    description: "ID of the user."
    type: int
    required: true
  operation:
    description: "Operation to perform."
    type: str
    required: true
    choices: ["list", "assign", "remove"]
  role_id:
    description: "ID of the role."
    type: int
  assignment_id:
    description: "ID of the assignment."
    type: int
"""

EXAMPLES = r"""
- name: List, assign or remove global roles for a user
  ebdruplab.semaphoreui.user_global_role:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    user_id: 1
    operation: list
  register: user_global_role_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
assignments:
  description: "Semaphore assignments."
  type: list
  returned: when the API returns this result
assignment:
  description: "Semaphore assignment."
  type: dict
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            user_id=dict(type="int", required=True),
            operation=dict(type="str", required=True, choices=["list", "assign", "remove"]),
            role_id=dict(type="int"),
            assignment_id=dict(type="int"),
        ),
        required_if=[
            ["operation", "assign", ["role_id"]],
            ["operation", "remove", ["assignment_id"]],
        ],
    )
    p = api.params
    path = "/users/{user_id}/global-roles"
    if p["operation"] == "list":
        api.read(path, "assignments", list)
    elif p["operation"] == "assign":
        existing = api.lookup(path, {"role_id": p["role_id"]}, parents=("user_id",))
        if existing is not None:
            api.module.exit_json(changed=False, status=200, assignment=existing)
        api.write("POST", path, body={"role_id": p["role_id"]}, key="assignment")
    else:
        existing = api.lookup(path, {"id": p["assignment_id"]}, parents=("user_id",))
        api.delete(path + "/{assignment_id}", present=existing is not None)


if __name__ == "__main__":
    main()
