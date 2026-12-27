#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: global_permissions
short_description: List available global permission bits
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "List available global permission bits using C(GET /global-roles/permissions)."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
"""

EXAMPLES = r"""
- name: List available global permission bits
  ebdruplab.semaphoreui.global_permissions:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
  register: global_permissions_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
permissions:
  description: "Semaphore permissions."
  type: list
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore({})
    api.read("/global-roles/permissions", "permissions", list)


if __name__ == "__main__":
    main()
