#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_stats
short_description: Read daily task statistics for a project or template
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "Read daily task statistics for a project or template."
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
  user_id:
    description: "ID of the user."
    type: int
  start:
    description: "Start date in YYYY-MM-DD format."
    type: str
  end:
    description: "End date in YYYY-MM-DD format."
    type: str
"""

EXAMPLES = r"""
- name: Read daily task statistics for a project or template
  ebdruplab.semaphoreui.project_stats:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    start: '2026-01-01'
  register: project_stats_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
stats:
  description: "Semaphore stats."
  type: list
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            template_id=dict(type="int"),
            user_id=dict(type="int"),
            start=dict(type="str"),
            end=dict(type="str"),
        ),
    )
    p = api.params
    path = "/project/{project_id}/stats"
    if p["template_id"] is not None:
        path = "/project/{project_id}/templates/{template_id}/stats"
    query = {key: p[key] for key in ("start", "end", "user_id")}
    api.read(path, "stats", list, query=query)


if __name__ == "__main__":
    main()
