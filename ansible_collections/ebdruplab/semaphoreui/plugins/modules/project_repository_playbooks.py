#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_repository_playbooks
short_description: Find playbooks and files in a repository
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "Browse repository files on Semaphore v2.20.26 or a compatible server."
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
  branch:
    description: "Branch to browse. Defaults to the repository branch."
    type: str
  app:
    description: "Application identifier used to filter files."
    type: str
  directory:
    description: "Directory relative to the repository root."
    type: str
"""

EXAMPLES = r"""
- name: Find playbooks and files in a repository
  ebdruplab.semaphoreui.project_repository_playbooks:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    repository_id: 1
    branch: main
    app: ansible
  register: project_repository_playbooks_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
playbooks:
  description: "Semaphore playbooks."
  type: list
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            repository_id=dict(type="int", required=True),
            branch=dict(type="str"),
            app=dict(type="str"),
            directory=dict(type="str"),
        ),
    )
    p = api.params
    query = {"branch": p["branch"], "app": p["app"], "dir": p["directory"]}
    api.read("/project/{project_id}/repositories/{repository_id}/playbooks", "playbooks", list, query=query)


if __name__ == "__main__":
    main()
