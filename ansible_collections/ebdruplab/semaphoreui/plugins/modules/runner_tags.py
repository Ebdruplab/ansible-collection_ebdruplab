#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: runner_tags
short_description: List global runner tags
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "List global runner tags using C(GET /runner_tags)."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
"""

EXAMPLES = r"""
- name: List global runner tags
  ebdruplab.semaphoreui.runner_tags:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
  register: runner_tags_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
tags:
  description: "Semaphore tags."
  type: list
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore({})
    api.read("/runner_tags", "tags", list)


if __name__ == "__main__":
    main()
