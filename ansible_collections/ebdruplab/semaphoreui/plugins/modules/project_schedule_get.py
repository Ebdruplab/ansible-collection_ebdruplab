#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License

DOCUMENTATION = r'''
---
module: project_schedule_get
short_description: Get a schedule by ID for a Semaphore project
version_added: "1.0.0"
description:
  - Retrieves a specific schedule from a Semaphore project.
options:
  host:
    description: Hostname or IP of the Semaphore server (with protocol).
    type: str
    required: true
  port:
    description: Port number where the Semaphore API is listening.
    type: int
    required: true
  project_id:
    description: ID of the project that the schedule belongs to.
    type: int
    required: true
  schedule_id:
    description: ID of the schedule to retrieve.
    type: int
    required: true
  session_cookie:
    description: Session authentication cookie.
    type: str
    required: false
    no_log: true
  api_token:
    description: API token for authentication.
    type: str
    required: false
    no_log: true
  validate_certs:
    description: Whether to validate SSL/TLS certificates.
    type: bool
    default: true
author:
  - "Kristian Ebdrup (@kris9854)"
'''

EXAMPLES = r'''
- name: Get a schedule
  ebdruplab.semaphoreui.project_schedule_get:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    schedule_id: 5
'''

RETURN = r'''
schedule:
  description: The schedule object retrieved from the API.
  type: dict
  returned: always
'''

from ..module_utils.semaphore_read import get_json, read_module


def main():
    module = read_module(
        project_id=dict(type="int", required=True),
        schedule_id=dict(type="int", required=True),
    )
    schedule = get_json(module, "/project/{project_id}/schedules/{schedule_id}")
    module.exit_json(changed=False, schedule=schedule)


if __name__ == "__main__":
    main()
