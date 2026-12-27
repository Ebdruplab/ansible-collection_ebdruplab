#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_role_list
short_description: List built-in, shared and project roles
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "List built-in, shared and project roles using C(GET /project/{project_id}/roles/all)."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: "ID of the project."
    type: int
    required: true
"""

EXAMPLES = r"""
- name: List built-in, shared and project roles
  ebdruplab.semaphoreui.project_role_list:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
  register: project_role_list_result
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
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
        ),
    )
    api.read("/project/{project_id}/roles/all", "roles", list)


if __name__ == "__main__":
    main()
