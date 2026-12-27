#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_environment_sync
short_description: Synchronize secrets in an environment
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "Synchronize secrets in an environment using C(POST /project/{project_id}/environment/{environment_id}/sync)."
  - "This action runs once per invocation outside check mode."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: "ID of the project."
    type: int
    required: true
  environment_id:
    description: "ID of the environment."
    type: int
    required: true
"""

EXAMPLES = r"""
- name: Synchronize secrets in an environment
  ebdruplab.semaphoreui.project_environment_sync:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    environment_id: 1
  register: project_environment_sync_result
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
            environment_id=dict(type="int", required=True),
        ),
    )
    api.write("POST", "/project/{project_id}/environment/{environment_id}/sync")


if __name__ == "__main__":
    main()
