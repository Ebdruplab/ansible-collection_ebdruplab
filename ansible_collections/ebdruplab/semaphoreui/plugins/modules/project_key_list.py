#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r'''
---
module: project_key_list
short_description: List access keys in Semaphore
version_added: "1.0.0"
description:
  - Retrieves a list of access keys stored in Semaphore for a specific project.
options:
  host:
    type: str
    required: true
    description: Hostname or IP of the Semaphore server (excluding protocol).
  port:
    type: int
    required: true
    description: Port of the Semaphore server (e.g., 3000).
  project_id:
    type: int
    required: true
    description: ID of the project to retrieve access keys from.
  session_cookie:
    type: str
    required: false
    no_log: true
    description: Session cookie from a previous login.
  api_token:
    type: str
    required: false
    no_log: true
    description: API token to authenticate instead of session cookie.
  validate_certs:
    type: bool
    default: true
    description: Whether to validate TLS certificates.
author:
  - "Kristian Ebdrup (@kris9854)"
'''

EXAMPLES = r'''
- name: List access keys in Semaphore for a project
  ebdruplab.semaphoreui.project_key_list:
    host: http://localhost
    port: 3000
    project_id: 1
    session_cookie: "{{ login_result.session_cookie }}"

- name: Display access keys
  debug:
    var: result.keys
'''

RETURN = r'''
keys:
  description: List of access keys available in the specified project.
  type: list
  returned: success
  elements: dict
'''

from ..module_utils.semaphore_read import get_json, read_module


def main():
    module = read_module(project_id=dict(type="int", required=True))
    keys = get_json(module, "/project/{project_id}/keys?sort=name&order=asc")
    if not isinstance(keys, list):
        module.fail_json(msg="Expected a list of keys from Semaphore.")
    module.exit_json(changed=False, keys=keys)


if __name__ == "__main__":
    main()
