#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: project_backup
short_description: Backup a Semaphore project
version_added: "1.0.0"
description:
  - Fetches a complete backup of a Semaphore project by project ID via C(GET /api/project/{project_id}/backup).
  - Useful for discovering resources (e.g. schedules) when list endpoints are not available.
options:
  host:
    description:
      - Base URL or IP of the Semaphore server, including protocol.
      - Example C(http://localhost) or C(https://semaphore.example.com).
    required: true
    type: str
  port:
    description:
      - Port on which the Semaphore API is running (e.g. C(3000)).
    required: true
    type: int
  project_id:
    description:
      - ID of the project to back up.
    required: true
    type: int
  session_cookie:
    description:
      - Session cookie used for authentication.
    required: false
    type: str
    no_log: true
  api_token:
    description:
      - API token used for authentication.
    required: false
    type: str
    no_log: true
  validate_certs:
    description:
      - Whether to validate TLS certificates.
    required: false
    type: bool
    default: true
author:
  - "Kristian Ebdrup (@kris9854)"
"""

EXAMPLES = r"""
- name: Get project backup
  ebdruplab.semaphoreui.project_backup:
    host: http://localhost
    port: 3000
    project_id: 1
    api_token: "{{ semaphore_api_token }}"
  register: project_backup

- name: Use schedules from backup
  ansible.builtin.debug:
    var: project_backup.backup.schedules
"""

RETURN = r"""
changed:
  description: Always false; read-only operation.
  type: bool
  returned: always
status:
  description: HTTP status code returned by the API.
  type: int
  returned: success
backup:
  description: Backup data of the specified Semaphore project.
  type: dict
  returned: success
"""

from ..module_utils.semaphore_read import get_json, read_module


def main():
    module = read_module(project_id=dict(type="int", required=True))
    backup = get_json(module, "/project/{project_id}/backup")
    module.exit_json(changed=False, backup=backup, status=200)


if __name__ == "__main__":
    main()
