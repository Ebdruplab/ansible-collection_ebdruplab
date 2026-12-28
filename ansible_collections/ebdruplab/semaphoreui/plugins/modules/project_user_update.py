#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: project_user_update
short_description: Update a user's role in a Semaphore project
version_added: "2.0.0"
description:
  - Compare manual role slugs regardless of order. Keep mapped roles separate from direct grants.
  - Sets the role for an existing user linked to a project. Role input is case-insensitive and accepts common separators.
options:
  timeout:
    description: HTTP request timeout in seconds.
    type: int
    default: 30
  host:
    description: Base URL of the Semaphore server including scheme, for example http://localhost.
    type: str
    required: true
  port:
    description: Port where the Semaphore API is exposed, for example 3000.
    type: int
    required: true
  project_id:
    description: ID of the project that the user is linked to.
    type: int
    required: true
  user_id:
    description: ID of the user whose role will be updated.
    type: int
    required: true
  user:
    description: Payload containing the new role.
    type: dict
    required: true
    suboptions:
      role:
        description: Built-in label such as Owner, Manager, Task Runner or Guest. Mutually exclusive with C(roles).
        type: str
      roles:
        description: Non-empty list of exact role slugs. Requires a server with multiple-role support.
        type: list
        elements: str
        version_added: "5.0.0"
  session_cookie:
    description: Session cookie for authentication. Use this or api_token.
    type: str
    required: false
    no_log: true
  api_token:
    description: API token for authentication. Use this or session_cookie.
    type: str
    required: false
    no_log: true
  validate_certs:
    description: Validate TLS certificates when using HTTPS.
    type: bool
    default: true
author:
  - "Kristian Ebdrup (@kris9854)"
"""

EXAMPLES = r"""
- name: Set user role to Owner
  ebdruplab.semaphoreui.project_user_update:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    user_id: 2
    user:
      role: "Owner"

- name: Set user role to Task Runner (any separator/case accepted)
  ebdruplab.semaphoreui.project_user_update:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    user_id: 2
    user:
      role: "task_runner"
"""

RETURN = r"""
status:
  description: HTTP status code (204 on success).
  type: int
  returned: always
changed:
  description: Whether an update occurred.
  type: bool
  returned: always
"""

from ..module_utils.semaphore_endpoint import Semaphore
from ..module_utils.semaphore_project import manage_membership


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            user_id=dict(type="int", required=True),
            user=dict(
                type="dict",
                required=True,
                mutually_exclusive=[["role", "roles"]],
                required_one_of=[["role", "roles"]],
                options=dict(
                    role=dict(type="str"),
                    roles=dict(type="list", elements="str"),
                ),
            ),
        ),
    )
    manage_membership(api, create=False)


if __name__ == "__main__":
    main()
