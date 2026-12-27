#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_task_history
short_description: Read project or template task history
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "Omit O(template_id) for all project templates. Set O(recent=false) for the unpaged tasks route."
  - "Older servers may ignore O(before) or omit the pagination headers."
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
  recent:
    description: "Use the last-tasks route for cursor pagination."
    type: bool
    default: true
  count:
    description: "Page size from 1 to 200 for recent tasks."
    type: int
  before:
    description: "Return tasks older than this task ID when supported by the server."
    type: int
"""

EXAMPLES = r"""
- name: Read project or template task history
  ebdruplab.semaphoreui.project_task_history:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    count: 20
  register: project_task_history_result

- name: Read project or template task history
  ebdruplab.semaphoreui.project_task_history:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    template_id: 1
    recent: false
  register: project_task_history_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
tasks:
  description: "Semaphore tasks."
  type: list
  returned: when the API returns this result
has_next:
  description: "Whether the server reports an older page."
  type: bool
  returned: when the API returns this result
next_before:
  description: "Cursor for the next page of older tasks."
  type: int
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            template_id=dict(type="int"),
            recent=dict(type="bool", default=True),
            count=dict(type="int"),
            before=dict(type="int"),
        ),
    )
    p = api.params
    path = "/project/{project_id}/tasks"
    if p["template_id"] is not None:
        path = "/project/{project_id}/templates/{template_id}/tasks"
    query = {key: p[key] for key in ("count", "before") if p[key] is not None}
    if p["recent"]:
        path += "/last"
    elif query:
        api.module.fail_json(msg="count and before require recent=true.")
    if not 1 <= query.get("count", 1) <= 200 or query.get("before", 1) < 1:
        api.module.fail_json(msg="Expected count from 1 to 200 and a positive before cursor.")
    tasks, status, headers = api.fetch(path, list, query=query)
    result = {}
    if "X-Has-Next" in headers:
        result["has_next"] = headers["X-Has-Next"].lower() == "true"
        if result["has_next"] and tasks:
            result["next_before"] = tasks[-1]["id"]
    api.module.exit_json(changed=False, tasks=tasks, status=status, **result)


if __name__ == "__main__":
    main()
