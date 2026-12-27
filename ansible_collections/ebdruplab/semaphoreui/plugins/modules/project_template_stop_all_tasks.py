#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_template_stop_all_tasks
short_description: Stop all tasks for a template
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "Stop all tasks for a template."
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
  force:
    description: "Force the tasks to stop."
    type: bool
    default: false
"""

EXAMPLES = r"""
- name: Stop all tasks for a template
  ebdruplab.semaphoreui.project_template_stop_all_tasks:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    template_id: 1
  register: project_template_stop_all_tasks_result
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
            template_id=dict(type="int", required=True),
            force=dict(type="bool", default=False),
        ),
    )
    api.write(
        "POST",
        "/project/{project_id}/templates/{template_id}/stop_all_tasks",
        body={"force": api.params["force"]},
    )


if __name__ == "__main__":
    main()
