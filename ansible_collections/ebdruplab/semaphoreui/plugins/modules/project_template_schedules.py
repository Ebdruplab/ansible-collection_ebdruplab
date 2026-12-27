#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_template_schedules
short_description: List repository-triggered schedules for a template
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "List repository-triggered schedules for a template using C(GET /project/{project_id}/templates/{template_id}/schedules)."
  - For ordinary cron schedules use M(ebdruplab.semaphoreui.project_schedule_list) and filter by template ID.
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: "ID of the project."
    type: int
    required: true
  template_id:
    description: "ID of the template."
    type: int
    required: true
"""

EXAMPLES = r"""
- name: List repository-triggered schedules for a template
  ebdruplab.semaphoreui.project_template_schedules:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    template_id: 1
  register: project_template_schedules_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
schedules:
  description: "Semaphore schedules."
  type: list
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            template_id=dict(type="int", required=True),
        ),
    )
    api.read("/project/{project_id}/templates/{template_id}/schedules", "schedules", list)


if __name__ == "__main__":
    main()
