#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: user_global_permissions
short_description: Inspect effective global permissions for a user
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "Inspect effective global permissions for a user using C(GET /users/{user_id}/global-permissions)."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  user_id:
    description: "ID of the user."
    type: int
    required: true
"""

EXAMPLES = r"""
- name: Inspect effective global permissions for a user
  ebdruplab.semaphoreui.user_global_permissions:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    user_id: 1
  register: user_global_permissions_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
permissions:
  description: "Semaphore permissions."
  type: dict
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            user_id=dict(type="int", required=True),
        ),
    )
    api.read("/users/{user_id}/global-permissions", "permissions", dict)


if __name__ == "__main__":
    main()
