#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_task_summary
short_description: Summarize recent task outcomes and durations
version_added: "5.1.0"
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - "Reports one page of recent tasks visible to the caller. Older servers can return fewer tasks."
  - "Includes total, status_counts, finished, unfinished and timed counts. Success percentage covers finished executions including stopped ones. The mean, median and maximum durations in seconds use only finished records with valid start and end times. Undefined metrics are omitted."
  - "Use M(ebdruplab.semaphoreui.project_template_statistics) to compare templates."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: ID of the project.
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
- name: "Summarize recent task outcomes and durations"
  ebdruplab.semaphoreui.project_task_summary:
    host: https://semaphore.example.org
    port: 443
    api_token: "{{ semaphore_api_token }}"
    project_id: 7
    template_id: 14
    count: 50
  register: report
"""

RETURN = r"""
status:
  description: HTTP status of the last successful request.
  type: int
  returned: success
summary:
  description: Task metrics for the selected sample.
  type: dict
  returned: success
error_task_ids:
  description: IDs of tasks with error status in the sample.
  type: list
  elements: int
  returned: success
unfinished_task_ids:
  description: IDs of tasks outside the success, error and stopped states.
  type: list
  elements: int
  returned: success
"""

from ..module_utils.semaphore_reports import FINISHED_TASK, ExecutionSummary, task_page


def main():
    api, tasks, status = task_page()
    summary = ExecutionSummary()
    errors = []
    unfinished = []
    for task in tasks:
        summary.add(task)
        if task["status"] == "error":
            errors.append(task["id"])
        elif task["status"] not in FINISHED_TASK:
            unfinished.append(task["id"])
    api.module.exit_json(
        changed=False,
        status=status,
        summary=summary.facts(),
        error_task_ids=errors,
        unfinished_task_ids=unfinished,
    )


if __name__ == "__main__":
    main()
