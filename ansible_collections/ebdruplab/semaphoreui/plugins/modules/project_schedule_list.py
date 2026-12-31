#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: project_schedule_list
short_description: List Semaphore project schedules
version_added: "2.0.2"
description:
  - Returns all schedules for a given project via C(GET /api/project/{project_id}/schedules).
  - Optional C(sort) and C(order) query parameters are passed through to the API if provided.
options:
  host:
    description:
      - Base URL of the Semaphore server including scheme (e.g. C(http://localhost)).
    type: str
    required: true
  port:
    description:
      - Port where the Semaphore API is exposed (e.g. C(3000)).
    type: int
    required: true
  project_id:
    description:
      - ID of the project to list schedules for.
    type: int
    required: true
  sort:
    description:
      - Optional sort field supported by the API (e.g. C(name)).
    type: str
    required: false
  order:
    description:
      - Optional order direction.
    type: str
    required: false
    choices: ["asc", "desc"]
  session_cookie:
    description:
      - Session cookie for authentication. Use this or C(api_token).
    type: str
    required: false
    no_log: true
  api_token:
    description:
      - Bearer token for authentication. Use this or C(session_cookie).
    type: str
    required: false
    no_log: true
  validate_certs:
    description:
      - Whether to validate TLS certificates when using HTTPS.
    type: bool
    default: true

author:
  - "Kristian Ebdrup (@kris9854)"
"""

EXAMPLES = r"""
- name: List schedules for a project (token)
  ebdruplab.semaphoreui.project_schedule_list:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
  register: schedules_result

- name: List schedules for a project (session) sorted by name
  ebdruplab.semaphoreui.project_schedule_list:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    sort: name
    order: asc
  register: schedules_result
"""

RETURN = r"""
schedules:
  description:
    - List of schedule objects.
  type: list
  returned: success
status:
  description:
    - HTTP status code (C(200) on success).
  type: int
  returned: always
"""

from ..module_utils.semaphore_read import get_json, read_module


def main():
    module = read_module(
        project_id=dict(type="int", required=True),
        sort=dict(type="str", required=False),
        order=dict(type="str", choices=["asc", "desc"]),
    )
    schedules = get_json(module, "/project/{project_id}/schedules", fallback=[])
    module.exit_json(changed=False, schedules=schedules, status=200)


if __name__ == "__main__":
    main()
