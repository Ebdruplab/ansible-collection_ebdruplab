#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: project_environment_get
short_description: Retrieve a specific environment from a Semaphore project
version_added: "1.0.0"
description:
  - Fetches the details of a specific environment by ID within a Semaphore project.
options:
  host:
    description:
      - Hostname or IP of the Semaphore server (including http/https).
    required: true
    type: str
  port:
    description:
      - Port where the Semaphore API is running.
    required: true
    type: int
  project_id:
    description:
      - ID of the Semaphore project.
    required: true
    type: int
  environment_id:
    description:
      - ID of the environment to retrieve.
    required: true
    type: int
  session_cookie:
    description:
      - Session authentication cookie.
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
- name: Retrieve a project environment
  ebdruplab.semaphoreui.project_environment_get:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    environment_id: 4
  register: env_info

- name: Show environment details
  debug:
    var: env_info.environment
"""

RETURN = r"""
environment:
  description: Details of the requested environment.
  type: dict
  returned: success
  sample:
    id: 4
    name: "Production"
    env: '{"KEY": "VALUE"}'
    json: '{"config": "abc"}'
    project_id: 1

status:
  description: HTTP status code from the Semaphore API.
  type: int
  returned: always
  sample: 200
"""

from ..module_utils.semaphore_read import get_json, read_module


def main():
    module = read_module(
        project_id=dict(type="int", required=True),
        environment_id=dict(type="int", required=True),
    )
    environment = get_json(module, "/project/{project_id}/environment/{environment_id}")
    module.exit_json(changed=False, environment=environment, status=200)


if __name__ == "__main__":
    main()
