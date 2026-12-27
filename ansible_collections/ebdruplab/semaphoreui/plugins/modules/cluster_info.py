#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: cluster_info
short_description: Inspect Semaphore cluster status
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "Inspect Semaphore cluster status using C(GET /cluster)."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
"""

EXAMPLES = r"""
- name: Inspect Semaphore cluster status
  ebdruplab.semaphoreui.cluster_info:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
  register: cluster_info_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
cluster:
  description: "Semaphore cluster."
  type: dict
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore({})
    api.read("/cluster", "cluster", dict)


if __name__ == "__main__":
    main()
