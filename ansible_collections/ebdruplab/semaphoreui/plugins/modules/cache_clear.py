#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: cache_clear
short_description: Clear the global Semaphore cache
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "Clear the global Semaphore cache using C(DELETE /cache)."
  - "This action runs once per invocation outside check mode."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
"""

EXAMPLES = r"""
- name: Clear the global Semaphore cache
  ebdruplab.semaphoreui.cache_clear:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
  register: cache_clear_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore({})
    api.write("DELETE", "/cache")


if __name__ == "__main__":
    main()
