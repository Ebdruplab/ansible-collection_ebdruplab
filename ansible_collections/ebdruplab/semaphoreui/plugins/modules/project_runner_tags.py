#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_runner_tags
short_description: List project runner tags
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "List project runner tags using C(GET /project/{project_id}/runner_tags)."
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
- name: List project runner tags
  ebdruplab.semaphoreui.project_runner_tags:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
  register: project_runner_tags_result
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
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
        ),
    )
    api.read("/project/{project_id}/runner_tags", "tags", list)


if __name__ == "__main__":
    main()
