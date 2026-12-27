#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_schedule_active
short_description: Enable or disable a project schedule
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "Enable or disable a project schedule."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: "ID of the project."
    type: int
    required: true
  schedule_id:
    description: "ID of the schedule."
    type: int
    required: true
  active:
    description: "Whether to enable this schedule."
    type: bool
    required: true
"""

EXAMPLES = r"""
- name: Enable or disable a project schedule
  ebdruplab.semaphoreui.project_schedule_active:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    schedule_id: 1
    active: false
  register: project_schedule_active_result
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
            schedule_id=dict(type="int", required=True),
            active=dict(type="bool", required=True),
        ),
    )
    api.set_field("PUT", "/project/{project_id}/schedules/{schedule_id}/active", "active")


if __name__ == "__main__":
    main()
