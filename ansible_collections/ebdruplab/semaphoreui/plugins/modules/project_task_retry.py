#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_task_retry
short_description: Start a new run of a failed Semaphore task
version_added: "5.1.0"
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - Reads the original task and requires status C(error). Workflow tasks must be retried through their workflow.
  - Reuses the template ID and stored runtime fields listed under O(task), excluding C(secret) and C(message).
  - Supply required secrets again. Overrides replace whole fields, including C(params) and C(environment).
  - Check mode reads and validates the failed task without submitting it.
  - Each invocation starts a new task. Check task history before repeating an interrupted submission.
  - Use M(ebdruplab.semaphoreui.project_task_wait) with the new task ID to resume polling.
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: ID of the project.
    type: int
    required: true
  task_id:
    description: ID of the failed task.
    type: int
    required: true
  task:
    description:
      - Optional runtime fields for the new task. Use C(no_log=true) for sensitive data.
      - Accepts numeric C(inventory_id) and C(build_task_id), a C(params) mapping and string fields
        C(playbook), C(arguments), C(git_branch), C(commit_hash), C(limit) and C(message).
      - C(environment) and C(secret) accept a JSON object string or a mapping.
    type: dict
  wait:
    description: Wait for task completion. Set to C(false) to return after submission.
    type: bool
    default: true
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
- name: "Retry one failed deployment and return its new task ID"
  ebdruplab.semaphoreui.project_task_retry:
    host: https://semaphore.example.org
    port: 443
    api_token: "{{ semaphore_api_token }}"
    project_id: 7
    task_id: 123
    wait: false
    task:
      message: Retry after restoring the repository
  register: submitted
  no_log: true
"""

RETURN = r"""
task_id:
  description: ID of the newly submitted task.
  type: int
  returned: after submission
task_status:
  description: Last observed Semaphore task status.
  type: str
  returned: when reported by Semaphore
status:
  description: HTTP status of the last request.
  type: int
  returned: after an HTTP request
template_id:
  description: Template that would run.
  type: int
  returned: in check mode
"""

from ..module_utils.semaphore_tasks import submit_task


def main():
    submit_task(retry=True)


if __name__ == "__main__":
    main()
