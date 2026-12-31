#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: project_user_list
short_description: List users linked to a Semaphore project
version_added: "2.0.0"
description:
  - Retrieves users linked to a specific project, with sortable and orderable results.
options:
  host:
    description: URL (with scheme) or IP of the Semaphore server.
    type: str
    required: true
  port:
    description: API port (e.g. 3000).
    type: int
    required: true
  project_id:
    description: Project ID to list users for.
    type: int
    required: true
  sort:
    description: Sort field.
    type: str
    choices: [name, username, email, role]
    default: name
  order:
    description: Sort order.
    type: str
    choices: [asc, desc]
    default: asc
  session_cookie:
    description: Session cookie for authentication.
    type: str
    required: false
    no_log: true
  api_token:
    description: API token for authentication.
    type: str
    required: false
    no_log: true
  validate_certs:
    description: Validate TLS certificates.
    type: bool
    default: true
author:
  - "Kristian Ebdrup (@kris9854)"
"""

EXAMPLES = r"""
- name: List project users (default sort by name asc)
  ebdruplab.semaphoreui.project_user_list:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1

- name: List project users sorted by email desc
  ebdruplab.semaphoreui.project_user_list:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    sort: email
    order: desc
"""

RETURN = r"""
users:
  description: List of users linked to the project.
  type: list
  returned: success
status:
  description: HTTP status code.
  type: int
  returned: always
"""

from ..module_utils.semaphore_read import get_json, read_module


def main():
    module = read_module(
        project_id=dict(type="int", required=True),
        sort=dict(type="str", default="name", choices=["name", "username", "email", "role"]),
        order=dict(type="str", default="asc", choices=["asc", "desc"]),
    )
    users = get_json(module, "/project/{project_id}/users", fallback=[])
    module.exit_json(changed=False, users=users, status=200)


if __name__ == "__main__":
    main()
