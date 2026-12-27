#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: admin_info
short_description: Get administrative server information
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "Get administrative server information using C(GET /admin/info)."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
"""

EXAMPLES = r"""
- name: Get administrative server information
  ebdruplab.semaphoreui.admin_info:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
  register: admin_info_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
info:
  description: "Semaphore info."
  type: dict
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore({})
    api.read("/admin/info", "info", dict)


if __name__ == "__main__":
    main()
