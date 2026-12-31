#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r'''
---
module: project_role
short_description: Get user role and permissions for a Semaphore project
version_added: "1.0.0"
description:
  - Fetches the current user's role and permission level for the specified project.
options:
  host:
    description:
      - Hostname or IP of the Semaphore server (with http or https).
    type: str
    required: true
  port:
    description:
      - Port number the Semaphore API is listening on.
    type: int
    required: true
  project_id:
    description:
      - ID of the Semaphore project.
    type: int
    required: true
  session_cookie:
    description:
      - Session cookie for authentication.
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
      - Whether to validate TLS certificates.
    type: bool
    default: true
author:
  - "Kristian Ebdrup (@kris9854)"
'''

EXAMPLES = r'''
- name: Fetch project role for current user
  ebdruplab.semaphoreui.project_role:
    host: http://localhost
    port: 3000
    api_token: "abcd1234"
    project_id: 1
'''

RETURN = r'''
role:
  description: The user's role in the project (e.g., owner, admin, etc.)
  type: str
  returned: always
permissions:
  description: Bitmask integer describing user permissions.
  type: int
  returned: always
'''

from ..module_utils.semaphore_read import get_json, read_module


def main():
    module = read_module(project_id=dict(type="int", required=True))
    role = get_json(module, "/project/{project_id}/role")
    if not isinstance(role, dict) or "role" not in role or "permissions" not in role:
        module.fail_json(msg="Malformed project role data.")
    module.exit_json(changed=False, **role)


if __name__ == "__main__":
    main()
