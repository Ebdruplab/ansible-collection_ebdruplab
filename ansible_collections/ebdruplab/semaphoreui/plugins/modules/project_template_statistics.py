#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_template_statistics
short_description: Compare recent task performance across templates
version_added: "5.1.0"
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - "Reports one page of recent tasks visible to the caller. Older servers can return fewer tasks."
  - "Groups the project sample by template ID. A template with no task in this page does not appear. Tasks without positive template IDs are counted separately."
  - "Includes total, status_counts, finished, unfinished and timed counts. Success percentage covers finished executions including stopped ones. The mean, median and maximum durations in seconds use only finished records with valid start and end times. Undefined metrics are omitted."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: ID of the project.
    type: int
    required: true
  count:
    description: Number of recent tasks to request, from 1 to 200.
    type: int
    default: 100
"""

EXAMPLES = r"""
- name: "Compare recent task performance across templates"
  ebdruplab.semaphoreui.project_template_statistics:
    host: https://semaphore.example.org
    port: 443
    api_token: "{{ semaphore_api_token }}"
    project_id: 7
    count: 50
  register: report
"""

RETURN = r"""
status:
  description: HTTP status of the last successful request.
  type: int
  returned: success
templates:
  description: Metrics by template_id in ascending ID order.
  type: list
  elements: dict
  returned: success
unassigned:
  description: Number of tasks without a positive template ID.
  type: int
  returned: success
"""

from collections import defaultdict

from ..module_utils.semaphore_reports import (
    ExecutionSummary,
    task_page,
    valid_id,
)


def main():
    api, tasks, status = task_page(by_template=True)
    groups = defaultdict(ExecutionSummary)
    unassigned = 0
    for task in tasks:
        if valid_id(task.get("template_id")):
            groups[task["template_id"]].add(task)
        else:
            unassigned += 1
    templates = []
    for key in sorted(groups):
        templates.append({"template_id": key, **groups.pop(key).facts()})
    api.module.exit_json(changed=False, status=status, templates=templates, unassigned=unassigned)


if __name__ == "__main__":
    main()
