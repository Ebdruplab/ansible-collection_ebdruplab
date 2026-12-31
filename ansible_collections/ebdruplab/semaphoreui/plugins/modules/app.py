#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: app
short_description: Read, configure, activate or remove a Semaphore application
version_added: "5.0.0"
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - "Read, configure, activate or remove a Semaphore application."
  - "Use C(no_log=true) on tasks handling sensitive data, including registered results."
  - "Required parameters by operation are listed below."
  - "For C(create), C(update) supply O(app)."
  - "For C(set_active) supply O(active)."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  app_id:
    description: "Application identifier."
    type: str
    required: true
  operation:
    description: "Operation to perform."
    type: str
    required: true
    choices: ["get", "create", "update", "set_active", "delete"]
  app:
    description: "Application properties, including path, args, priority, title, icon, color, dark_color and active."
    type: dict
  active:
    description: "Desired availability for C(set_active)."
    type: bool
"""

EXAMPLES = r"""
- name: Read, configure, activate or remove a Semaphore application
  ebdruplab.semaphoreui.app:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    app_id: ansible
    operation: get
  register: app_result
  no_log: true
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
app:
  description: "Semaphore app."
  type: dict
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            app_id=dict(type="str", required=True),
            operation=dict(
                type="str", required=True, choices=["get", "create", "update", "set_active", "delete"]
            ),
            app=dict(type="dict", no_log=True),
            active=dict(type="bool"),
        ),
        sensitive=True,
        required_if=[
            ["operation", "create", ["app"]],
            ["operation", "update", ["app"]],
            ["operation", "set_active", ["active"]],
        ],
    )
    p = api.params
    path = "/apps/{app_id}"
    op = p["operation"]
    if op == "get":
        api.read(path, "app", dict)
    elif op == "set_active":
        api.set_field("POST", path + "/active", "active")
    elif op == "delete":
        api.delete(path)
    elif op == "create":
        if api.lookup("/apps", {"id": p["app_id"]}) is not None:
            api.module.exit_json(changed=False, status=200)
        api.write("POST", path, body=p["app"])
    else:
        current, _, _ = api.fetch(path, dict)
        changed = any(key not in current or current[key] != value for key, value in p["app"].items())
        if changed:
            current.update(p["app"])
        api.write("PUT", path, body=current, changed=changed)


if __name__ == "__main__":
    main()
