#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: project_integration_delete
short_description: Delete a Semaphore project integration
version_added: "2.0.0"
description:
  - Check for the resource first and report no change if it is already absent.
  - Removes an integration from a Semaphore project.
options:
  timeout:
    description: HTTP request timeout in seconds.
    type: int
    default: 30
  host:
    description:
      - Base URL (scheme + host) of the Semaphore server, for example C(http://localhost).
    type: str
    required: true
  port:
    description:
      - Port where the Semaphore API is exposed, for example C(3000).
    type: int
    required: true
  project_id:
    description:
      - ID of the project that owns the integration.
    type: int
    required: true
  integration_id:
    description:
      - ID of the integration to delete.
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
- name: Delete integration (session)
  ebdruplab.semaphoreui.project_integration_delete:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    integration_id: 11

- name: Delete integration (token)
  ebdruplab.semaphoreui.project_integration_delete:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    integration_id: 11
"""

RETURN = r"""
status:
  description: HTTP status code (204 on success).
  type: int
  returned: always
detail:
  description: Raw server response (if any).
  type: str
  returned: sometimes
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            integration_id=dict(type="int", required=True),
        ),
        sensitive=True,
    )
    api.delete("/project/{project_id}/integrations/{integration_id}", detail=True)


if __name__ == "__main__":
    main()
