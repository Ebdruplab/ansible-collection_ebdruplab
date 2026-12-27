#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_repository_branches
short_description: List remote Git branches for a repository
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "List remote Git branches for a repository using C(GET /project/{project_id}/repositories/{repository_id}/branches)."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: "ID of the project."
    type: int
    required: true
  repository_id:
    description: "ID of the repository."
    type: int
    required: true
"""

EXAMPLES = r"""
- name: List remote Git branches for a repository
  ebdruplab.semaphoreui.project_repository_branches:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    repository_id: 1
  register: project_repository_branches_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
branches:
  description: "Semaphore branches."
  type: list
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            repository_id=dict(type="int", required=True),
        ),
    )
    api.read("/project/{project_id}/repositories/{repository_id}/branches", "branches", list)


if __name__ == "__main__":
    main()
