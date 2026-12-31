#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: project_integration_extraction_value_list
short_description: List extracted values for a Semaphore integration
version_added: "2.0.0"
description:
  - Return all extraction rules linked to a specific integration in a Semaphore project.
  - This is a read-only helper module.

options:
  host:
    description:
      - Base URL of the Semaphore server, including the scheme.
      - "Example: C(http://localhost)."
    type: str
    required: true
  port:
    description:
      - TCP port where the Semaphore API is exposed.
    type: int
    required: true
  project_id:
    description:
      - Numeric ID of the project that owns the integration.
    type: int
    required: true
  integration_id:
    description:
      - Numeric ID of the integration whose extraction rules should be listed.
    type: int
    required: true
  session_cookie:
    description:
      - Session cookie used for authentication.
      - Use this or O(api_token).
    type: str
    required: false
    no_log: true
  api_token:
    description:
      - Bearer API token used for authentication.
      - Use this or O(session_cookie).
    type: str
    required: false
    no_log: true
  validate_certs:
    description:
      - Validate TLS certificates when using HTTPS.
    type: bool
    default: true

author:
  - "Kristian Ebdrup (@kris9854)"
"""

EXAMPLES = r"""
- name: List extracted values for an integration (token)
  ebdruplab.semaphoreui.project_integration_extraction_value_list:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    integration_id: 11
  register: extract_values

- name: Show count
  ansible.builtin.debug:
    msg: "Found {{ extract_values.extracted_values | length }} extracted value(s)."

- name: List extracted values for an integration (session)
  ebdruplab.semaphoreui.project_integration_extraction_value_list:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    integration_id: 11
  register: extract_values_session
"""

RETURN = r"""
extracted_values:
  description:
    - List of extraction value objects returned by the Semaphore API.
  type: list
  returned: success
status:
  description:
    - HTTP status code returned by the API.
  type: int
  returned: always
"""

from ..module_utils.semaphore_read import get_json, read_module


def main():
    module = read_module(
        project_id=dict(type="int", required=True),
        integration_id=dict(type="int", required=True),
    )
    extracted_values = get_json(module, "/project/{project_id}/integrations/{integration_id}/values", fallback=[])
    module.exit_json(changed=False, extracted_values=extracted_values, status=200)


if __name__ == "__main__":
    main()
