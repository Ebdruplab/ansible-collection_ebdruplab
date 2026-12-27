#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_leave
short_description: Remove the authenticated user from a project
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "Remove the authenticated user from a project using C(DELETE /project/{project_id}/me)."
  - "This action runs once per invocation outside check mode."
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
- name: Remove the authenticated user from a project
  ebdruplab.semaphoreui.project_leave:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
  register: project_leave_result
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
        ),
    )
    api.write("DELETE", "/project/{project_id}/me")


if __name__ == "__main__":
    main()
