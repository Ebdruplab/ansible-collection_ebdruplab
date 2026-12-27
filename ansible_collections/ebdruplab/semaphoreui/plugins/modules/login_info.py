#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: login_info
short_description: Discover available login methods
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "Read public login provider metadata without sending credentials."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
"""

EXAMPLES = r"""
- name: Discover available login methods
  ebdruplab.semaphoreui.login_info:
    host: http://localhost
    port: 3000
  register: login_info_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
login:
  description: "Semaphore login."
  type: dict
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        {},
        authenticated=False,
    )
    api.read("/auth/login", "login", dict, headers={})


if __name__ == "__main__":
    main()
