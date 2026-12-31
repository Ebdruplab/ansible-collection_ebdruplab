#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: project_integration_list
short_description: List Semaphore project integrations
version_added: "2.0.0"
description:
  - Returns all integrations for a given project.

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
      - ID of the project to list integrations for.
    type: int
    required: true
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
- name: List integrations for a project (token)
  ebdruplab.semaphoreui.project_integration_list:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
  register: integrations_result

- name: List integrations for a project (session)
  ebdruplab.semaphoreui.project_integration_list:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
  register: integrations_result
"""

RETURN = r"""
integrations:
  description:
    - List of integration objects.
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
    module = read_module(project_id=dict(type="int", required=True))
    integrations = get_json(module, "/project/{project_id}/integrations", fallback=[])
    module.exit_json(changed=False, integrations=integrations, status=200)


if __name__ == "__main__":
    main()
