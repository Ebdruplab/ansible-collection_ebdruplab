#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_task_overdue
short_description: Find unfinished tasks older than a threshold
version_added: "5.1.0"
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - "Reports one page of recent tasks visible to the caller. Older servers can return fewer tasks."
  - "Age is measured from task creation, including time queued or awaiting confirmation. This module never cancels tasks."
  - "Records with missing, invalid or future creation times are reported separately."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: ID of the project.
    type: int
    required: true
  age_seconds:
    description: Minimum age in seconds, inclusive. Must be positive.
    type: int
    required: true
  template_id:
    description: Restrict the sample to one template.
    type: int
  count:
    description: Number of recent tasks to request, from 1 to 200.
    type: int
    default: 100
"""

EXAMPLES = r"""
- name: "Find unfinished tasks older than a threshold"
  ebdruplab.semaphoreui.project_task_overdue:
    host: https://semaphore.example.org
    port: 443
    api_token: "{{ semaphore_api_token }}"
    project_id: 7
    age_seconds: 3600
    template_id: 14
    count: 50
  register: report
"""

RETURN = r"""
status:
  description: HTTP status of the last successful request.
  type: int
  returned: success
overdue:
  description: Task IDs, states and age_seconds for matching tasks.
  type: list
  elements: dict
  returned: success
unknown_age_ids:
  description: Unfinished task IDs with unusable creation times.
  type: list
  elements: int
  returned: success
sample_size:
  description: Number of tasks inspected, including finished tasks.
  type: int
  returned: success
"""

from datetime import datetime, timezone

from ..module_utils.semaphore_reports import FINISHED_TASK, task_page, timestamp


def main():
    api, tasks, status = task_page(age_seconds={"type": "int", "required": True})
    now = datetime.now(timezone.utc)  # noqa: UP017 - support Python before 3.11
    overdue = []
    unknown = []
    for task in tasks:
        if task["status"] in FINISHED_TASK:
            continue
        created = timestamp(task.get("created"))
        if created is None or created > now:
            unknown.append(task["id"])
            continue
        age = int((now - created).total_seconds())
        if age >= api.params["age_seconds"]:
            overdue.append({"task_id": task["id"], "state": task["status"], "age_seconds": age})
    api.module.exit_json(
        changed=False, status=status, overdue=overdue, unknown_age_ids=unknown, sample_size=len(tasks)
    )


if __name__ == "__main__":
    main()
