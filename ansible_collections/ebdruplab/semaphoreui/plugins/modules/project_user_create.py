#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: project_user_create
short_description: Link a user to a Semaphore project with a role
version_added: "2.0.0"
description:
  - Compare manual role slugs regardless of order. Use M(ebdruplab.semaphoreui.project_user_update) to change existing grants.
  - Adds an existing user to a project with a specific role.
  - Supply one built-in role label or a list of role slugs.
options:
  timeout:
    description: HTTP request timeout in seconds.
    type: int
    default: 30
  host:
    description:
      - Base URL of the Semaphore server including scheme, e.g. C(http://localhost).
    type: str
    required: true
  port:
    description:
      - Port where the Semaphore API is exposed, e.g. C(3000).
    type: int
    required: true
  project_id:
    description:
      - ID of the project to link the user to.
    type: int
    required: true
  user:
    description:
      - User and role to add to the project.
    type: dict
    required: true
    suboptions:
      user_id:
        description:
          - ID of the existing user to link.
        type: int
        required: true
      role:
        description: Built-in label such as Owner, Manager, Task Runner or Guest. Mutually exclusive with C(roles).
        type: str
      roles:
        description: Non-empty list of exact role slugs. Requires a server with multiple-role support.
        type: list
        elements: str
        version_added: "5.0.0"
  session_cookie:
    description:
      - Session cookie for authentication. Use this or C(api_token).
    type: str
    required: false
    no_log: true
  api_token:
    description:
      - API token for authentication. Use this or C(session_cookie).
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
- name: Add user as Owner
  ebdruplab.semaphoreui.project_user_create:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    user:
      user_id: 42
      role: "Owner"

- name: Add user as Task Runner
  ebdruplab.semaphoreui.project_user_create:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    user:
      user_id: 99
      role: "Task Runner"
"""

RETURN = r"""
status:
  description:
    - HTTP status code (204 on success).
  type: int
  returned: always
user:
  description:
    - Echo of the assignment when the server returns no content.
  type: dict
  returned: success
"""

from ..module_utils.semaphore_endpoint import Semaphore
from ..module_utils.semaphore_project import manage_membership


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            user=dict(
                type="dict",
                required=True,
                mutually_exclusive=[["role", "roles"]],
                required_one_of=[["role", "roles"]],
                options=dict(
                    user_id=dict(type="int", required=True),
                    role=dict(type="str"),
                    roles=dict(type="list", elements="str"),
                ),
            ),
        ),
    )
    manage_membership(api, create=True)


if __name__ == "__main__":
    main()
