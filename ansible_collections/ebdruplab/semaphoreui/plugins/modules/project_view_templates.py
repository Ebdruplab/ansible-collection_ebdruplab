#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_view_templates
short_description: List templates in a project view
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "List templates in a project view using C(GET /project/{project_id}/views/{view_id}/templates)."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: "ID of the project."
    type: int
    required: true
  view_id:
    description: "ID of the view."
    type: int
    required: true
"""

EXAMPLES = r"""
- name: List templates in a project view
  ebdruplab.semaphoreui.project_view_templates:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    view_id: 1
  register: project_view_templates_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
templates:
  description: "Semaphore templates."
  type: list
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            view_id=dict(type="int", required=True),
        ),
    )
    api.read("/project/{project_id}/views/{view_id}/templates", "templates", list)


if __name__ == "__main__":
    main()
