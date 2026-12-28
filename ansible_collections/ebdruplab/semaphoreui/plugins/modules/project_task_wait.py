#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_task_wait
short_description: Wait for a Semaphore task to finish
version_added: "5.1.0"
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - Polls an existing task until it finishes or the wait expires. Also polls in check mode.
  - A timeout leaves the task running. Use the same task ID to resume waiting.
  - The module never confirms or rejects tasks awaiting approval.
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: ID of the project.
    type: int
    required: true
  task_id:
    description: ID of the task to monitor.
    type: int
    required: true
  wait_timeout:
    description: Maximum number of seconds to poll for completion. Must be positive.
    type: int
    default: 600
  poll_interval:
    description: Seconds between task status checks. Must be positive.
    type: int
    default: 5
  fail_on_error:
    description: Fail when polling ends with C(error) or C(stopped). Timeouts and API errors always fail.
    type: bool
    default: true
"""

EXAMPLES = r"""
- name: "Wait for the submitted task"
  ebdruplab.semaphoreui.project_task_wait:
    host: https://semaphore.example.org
    port: 443
    api_token: "{{ semaphore_api_token }}"
    project_id: 7
    task_id: "{{ submitted.task_id }}"
    wait_timeout: 900
    poll_interval: 10
  register: outcome
"""

RETURN = r"""
task_id:
  description: ID of the monitored task.
  type: int
  returned: success
task_status:
  description: Last observed Semaphore task status.
  type: str
  returned: when reported by Semaphore
status:
  description: HTTP status of the last request.
  type: int
  returned: after an HTTP request
"""

from ..module_utils.semaphore_tasks import task_api, wait_for_task


def main():
    api = task_api()
    wait_for_task(api, api.params["task_id"])


if __name__ == "__main__":
    main()
