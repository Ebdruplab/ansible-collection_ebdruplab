#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_template_inventory
short_description: Attach, detach or select a default template inventory
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "Checks the current association before writing. Some applications require attachment before selecting a default."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: "ID of the project."
    type: int
    required: true
  template_id:
    description: "ID of the template."
    type: int
    required: true
  inventory_id:
    description: "ID of the inventory."
    type: int
    required: true
  operation:
    description: "Operation to perform."
    type: str
    required: true
    choices: ["attach", "detach", "set_default"]
"""

EXAMPLES = r"""
- name: Attach, detach or select a default template inventory
  ebdruplab.semaphoreui.project_template_inventory:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    template_id: 1
    inventory_id: 1
    operation: set_default
  register: project_template_inventory_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            template_id=dict(type="int", required=True),
            inventory_id=dict(type="int", required=True),
            operation=dict(type="str", required=True, choices=["attach", "detach", "set_default"]),
        ),
    )
    p = api.params
    operation = p["operation"]
    if operation == "set_default":
        current, _, _ = api.fetch("/project/{project_id}/templates/{template_id}", dict)
        changed = current.get("inventory_id") != p["inventory_id"]
    else:
        current, _, _ = api.fetch("/project/{project_id}/inventory/{inventory_id}", dict)
        owner = current.get("template_id")
        if owner is not None and owner != p["template_id"] and operation == "attach":
            api.module.fail_json(msg="Inventory is attached to another template.")
        changed = (owner == p["template_id"]) != (operation == "attach")
    path = "/project/{project_id}/templates/{template_id}/inventory/{inventory_id}/{operation}"
    api.write("POST", path, changed=changed)


if __name__ == "__main__":
    main()
