#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: project_template_list
short_description: List templates in a Semaphore project
version_added: "1.0.0"
description:
  - Retrieves a list of templates from a specific Semaphore project.
options:
  host:
    description:
      - Hostname or IP of the Semaphore server (including protocol).
    type: str
    required: true
  port:
    description:
      - Port on which the Semaphore server is listening.
    type: int
    required: true
  project_id:
    description:
      - ID of the project to list templates for.
    type: int
    required: true
  session_cookie:
    description:
      - Session cookie for authentication (obtained from login module).
    type: str
    required: false
    no_log: true
  api_token:
    description:
      - API token for authentication.
    type: str
    required: false
    no_log: true
  validate_certs:
    description:
      - Whether to validate SSL certificates.
    type: bool
    default: true
  sort:
    description:
      - Field to sort by (e.g., C(name), C(type), etc.).
    type: str
    required: false
  order:
    description:
      - Sort order (ascending or descending).
    type: str
    required: false
    choices: ["asc", "desc"]
author:
  - "Kristian Ebdrup (@kris9854)"
"""

EXAMPLES = r"""
- name: List templates in a project (sorted by name ascending)
  ebdruplab.semaphoreui.project_template_list:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    sort: name
    order: asc
"""

RETURN = r"""
templates:
  description: List of templates in the specified project.
  type: list
  elements: dict
  returned: success
status:
  description: HTTP status code from the Semaphore API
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
    templates = get_json(module, "/project/{project_id}/templates", fallback=[])
    module.exit_json(changed=False, templates=templates, status=200)


if __name__ == "__main__":
    main()
