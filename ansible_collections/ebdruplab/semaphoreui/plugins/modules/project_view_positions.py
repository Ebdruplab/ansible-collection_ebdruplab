#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_view_positions
short_description: Set board view positions
version_added: "5.0.0"
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - "Set board view positions."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: "ID of the project."
    type: int
    required: true
  positions:
    description: "Mapping from view IDs to non-negative integer positions."
    type: dict
    required: true
"""

EXAMPLES = r"""
- name: Set board view positions
  ebdruplab.semaphoreui.project_view_positions:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    positions:
      '2': 0
      '3': 1
  register: project_view_positions_result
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
            positions=dict(type="dict", required=True),
        ),
    )
    positions = api.params["positions"]
    if not positions or any(
        not str(k).isdigit() or type(v) is not int or v < 0 for k, v in positions.items()
    ):
        api.module.fail_json(msg="Supply view IDs mapped to non-negative integer positions.")
    desired = {int(k): v for k, v in positions.items()}
    views, _, _ = api.fetch("/project/{project_id}/views", list)
    current = {view["id"]: view.get("position", 0) for view in views if view["id"] in desired}
    if len(current) != len(desired):
        api.module.fail_json(msg="Unknown view ID in positions.")
    changed = any(current[k] != v for k, v in desired.items())
    api.write("POST", "/project/{project_id}/views/positions", body=desired, changed=changed)


if __name__ == "__main__":
    main()
