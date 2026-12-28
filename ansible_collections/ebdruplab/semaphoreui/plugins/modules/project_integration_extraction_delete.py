#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: project_integration_extraction_delete
short_description: Delete an extracted value from a Semaphore integration
version_added: "2.0.0"
description: Delete a specific extracted value rule from a project integration.

options:
  timeout:
    description: HTTP request timeout in seconds.
    type: int
    default: 30
  host:
    description: Base URL of the Semaphore server (e.g. http://localhost).
    type: str
    required: true
  port:
    description: Port where the Semaphore API is exposed (e.g. 3000).
    type: int
    required: true
  project_id:
    description: ID of the project that owns the integration.
    type: int
    required: true
  integration_id:
    description: ID of the integration that holds the extracted value rule.
    type: int
    required: true
  extractvalue_id:
    aliases: [value_id]
    description: ID of the extracted value rule to delete.
    type: int
    required: true
  session_cookie:
    description: Session cookie for authentication. Use this or api_token.
    type: str
    required: false
    no_log: true
  api_token:
    description: Bearer API token for authentication. Use this or session_cookie.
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
- name: Delete extraction value (session)
  ebdruplab.semaphoreui.project_integration_extraction_delete:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    integration_id: 11
    extractvalue_id: 12

- name: Delete extraction value (token)
  ebdruplab.semaphoreui.project_integration_extraction_delete:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    integration_id: 11
    extractvalue_id: 12
"""

RETURN = r"""
status:
  description: HTTP status code from the API (204 on success).
  type: int
  returned: always
changed:
  description: Whether a deletion occurred (false if the rule was not found).
  type: bool
  returned: always
"""

from ..module_utils.semaphore_endpoint import Semaphore
from ..module_utils.semaphore_integration import delete_rule


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            integration_id=dict(type="int", required=True),
            extractvalue_id=dict(type="int", required=True, aliases=["value_id"]),
        ),
        sensitive=True,
    )
    delete_rule(api, "extractvalue_id")


if __name__ == "__main__":
    main()
