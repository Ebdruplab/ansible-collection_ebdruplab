#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_user_get
short_description: Get a project member by user ID
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "Get a project member by user ID using C(GET /project/{project_id}/users/{user_id})."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: "ID of the project."
    type: int
    required: true
  user_id:
    description: "ID of the user."
    type: int
    required: true
"""

EXAMPLES = r"""
- name: Get a project member by user ID
  ebdruplab.semaphoreui.project_user_get:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    user_id: 1
  register: project_user_get_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
user:
  description: "Semaphore user."
  type: dict
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            user_id=dict(type="int", required=True),
        ),
    )
    api.read("/project/{project_id}/users/{user_id}", "user", dict)


if __name__ == "__main__":
    main()
