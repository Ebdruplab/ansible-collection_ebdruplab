#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: project_integration_extraction_value_create
short_description: Create an extracted value for a Semaphore integration
version_added: "2.0.0"
description:
  - Create a new extraction rule for a Semaphore project integration.
  - Extraction rules map data from an incoming integration request to a Semaphore task variable.
  - This module is intended for creating missing rules. If you need to modify an existing rule,
    use M(ebdruplab.semaphoreui.project_integration_extraction_value_update).

options:
  timeout:
    description: HTTP request timeout in seconds.
    type: int
    default: 30
  state:
    description:
      - Reuse one exact match by name within this integration. Multiple matches fail.
      - Set to C(create) for an unconditional POST.
    type: str
    choices: [present, create]
    default: present
    version_added: "5.1.0"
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
      - Numeric ID of the integration that should receive the new extraction rule.
    type: int
    required: true
  value:
    description:
      - Definition of the extracted value rule to create.
    type: dict
    required: true
    suboptions:
      id:
        description:
          - Optional client-supplied ID.
          - Normally omitted and left to the Semaphore API.
        type: int
      name:
        description:
          - Human-readable display name for the extraction rule.
        type: str
        required: true
      value_source:
        description:
          - Where to read the value from in the incoming integration request.
        type: str
        default: body
      body_data_type:
        description:
          - Format of the request body when O(value.value_source=body).
          - Ignored by Semaphore for non-body sources.
        type: str
        default: json
      key:
        description:
          - Key, header name, query parameter, or JSON path to read from the incoming request.
          - "Example: C(payload.user.id) or C(X-Branch)."
        type: str
        required: true
      variable:
        description:
          - Destination variable name to store the extracted value under.
        type: str
        required: true
      variable_type:
        description:
          - Destination variable bucket in Semaphore.
          - The value is passed through to the API as provided by the module input.
        type: str
        default: environment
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
- name: Create a header extraction rule
  ebdruplab.semaphoreui.project_integration_extraction_value_create:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    integration_id: 11
    value:
      name: "Extract Branch"
      value_source: "headers"
      key: "X-Branch"
      variable: "git_branch"
      variable_type: "environment"

- name: Create a body extraction rule
  ebdruplab.semaphoreui.project_integration_extraction_value_create:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    integration_id: 11
    value:
      name: "Extract User ID"
      value_source: "body"
      body_data_type: "json"
      key: "payload.user.id"
      variable: "USER_ID"
      variable_type: "environment"
"""

RETURN = r"""
extracted_value:
  description:
    - Extracted value object returned by the Semaphore API.
  type: dict
  returned: success
status:
  description:
    - HTTP status code returned by the API.
  type: int
  returned: always
"""

from ..module_utils.semaphore_integration import manage_rule


def main():
    fields = dict(
        id=dict(type="int", required=False),
        name=dict(type="str", required=True),
        value_source=dict(type="str", required=False, default="body"),
        body_data_type=dict(type="str", required=False, default="json"),
        key=dict(type="str", required=True),
        variable=dict(type="str", required=True),
        variable_type=dict(type="str", required=False, default="environment"),
    )
    manage_rule("value", fields, create=True)


if __name__ == "__main__":
    main()
