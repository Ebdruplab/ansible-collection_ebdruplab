#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r'''
---
module: project_key_delete
short_description: Delete an access key in Semaphore
version_added: "1.0.0"
description:
  - Check for the resource first and report no change if it is already absent.
  - Deletes an access key stored in Semaphore.
options:
  timeout:
    description: HTTP request timeout in seconds.
    type: int
    default: 30
  host:
    description:
      - Hostname or IP of the Semaphore server (excluding protocol).
    type: str
    required: true
  port:
    description:
      - Port of the Semaphore server (e.g., 3000).
    type: int
    required: true
  project_id:
    description:
      - ID of the project the key belongs to.
    type: int
    required: true
  key_id:
    description:
      - ID of the access key to delete.
    type: int
    required: true
  session_cookie:
    description:
      - Session cookie from a previous login.
    type: str
    required: false
    no_log: true
  api_token:
    description:
      - API token to authenticate instead of session cookie.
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
- name: Delete an access key in Semaphore
  ebdruplab.semaphoreui.project_key_delete:
    host: http://localhost
    port: 3000
    project_id: 1
    key_id: 42
    session_cookie: "{{ login_result.session_cookie }}"
'''

RETURN = r'''
changed:
  description: Whether the key was successfully deleted.
  type: bool
  returned: always
'''

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            key_id=dict(type="int", required=True),
        ),
        sensitive=True,
    )
    api.delete("/project/{project_id}/keys/{key_id}")


if __name__ == "__main__":
    main()
