#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: project_environment_list
short_description: List environments in a Semaphore project
version_added: "1.0.0"
description:
  - Retrieves all environments associated with a given Semaphore project.
options:
  host:
    description:
      - Hostname or IP of the Semaphore server, including protocol (e.g., http://localhost).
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
  sort:
    description:
      - Field to sort the environments by.
    type: str
    default: name
    choices: ["name"]
  order:
    description:
      - Sort order direction.
    type: str
    default: desc
    choices: ["asc", "desc"]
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
- name: List environments in a project
  ebdruplab.semaphoreui.project_environment_list:
    host: http://localhost
    port: 3000
    project_id: 1
    session_cookie: "{{ login_result.session_cookie }}"

- name: List environments sorted ascending
  ebdruplab.semaphoreui.project_environment_list:
    host: http://localhost
    port: 3000
    project_id: 1
    order: asc
    api_token: "{{ token }}"
"""

RETURN = r"""
environments:
  description: List of environment objects.
  type: list
  elements: dict
  returned: success
  sample:
    - id: 4
      name: "Development"
      project_id: 1
      env: '{"DEBUG": "true"}'
      json: '{"extra": "data"}'
"""

from ..module_utils.semaphore_read import get_json, read_module


def main():
    module = read_module(
        project_id=dict(type="int", required=True),
        sort=dict(type="str", default="name", choices=["name"]),
        order=dict(type="str", default="desc", choices=["asc", "desc"]),
    )
    environments = get_json(module, "/project/{project_id}/environment")
    module.exit_json(changed=False, environments=environments)


if __name__ == "__main__":
    main()
