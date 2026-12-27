#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_schedule_validate
short_description: Validate a cron expression with Semaphore
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "Performs a non-mutating validation, including in check mode. An invalid expression fails the task."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: "ID of the project."
    type: int
    required: true
  cron_format:
    description: "Cron expression to check."
    type: str
    required: true
"""

EXAMPLES = r"""
- name: Validate a cron expression with Semaphore
  ebdruplab.semaphoreui.project_schedule_validate:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    cron_format: 15 2 * * *
  register: project_schedule_validate_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
valid:
  description: "True when the server accepts the expression."
  type: bool
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            cron_format=dict(type="str", required=True),
        ),
    )
    body = {"cron_format": api.params["cron_format"]}
    _, status, _ = api.call("POST", "/project/{project_id}/schedules/validate", body=body)
    api.module.exit_json(changed=False, valid=True, status=status)


if __name__ == "__main__":
    main()
