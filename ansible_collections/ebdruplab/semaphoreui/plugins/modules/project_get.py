#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: project_get
short_description: Fetch project details
version_added: "1.0.0"
description:
  - Retrieves a specific project's details by ID from Semaphore.
options:
  host:
    description:
      - Hostname or IP address of the Semaphore server (including protocol).
    required: true
    type: str
  port:
    description:
      - Port on which the Semaphore API is accessible.
    required: true
    type: int
  project_id:
    description:
      - ID of the Semaphore project to retrieve.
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
      - Bearer token for authentication.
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
- name: Get project by ID
  ebdruplab.semaphoreui.project_get:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
"""

RETURN = r"""
project:
  description: The project object returned by Semaphore.
  type: dict
  returned: always
"""

from ..module_utils.semaphore_read import get_json, read_module


def main():
    module = read_module(project_id=dict(type="int", required=True))
    project = get_json(module, "/project/{project_id}")
    module.exit_json(changed=False, project=project)


if __name__ == "__main__":
    main()
