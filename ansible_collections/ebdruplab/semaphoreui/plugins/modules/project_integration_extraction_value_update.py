#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: project_integration_extraction_value_update
short_description: Update an extracted value for a Semaphore integration
version_added: "2.0.0"
description:
  - Read the current configuration, preserve omitted fields and skip unchanged writes.
  - Update a specific extraction rule on a Semaphore project integration.
  - Use this module when the extraction rule already exists and you want to change one or more fields.

options:
  timeout:
    description: HTTP request timeout in seconds.
    type: int
    default: 30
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
      - Numeric ID of the integration that contains the extraction rule.
    type: int
    required: true
  extractvalue_id:
    aliases: [value_id]
    description:
      - Numeric ID of the extraction rule to update.
    type: int
    required: true
  value:
    description:
      - Fields to update on the extraction rule.
      - Any supplied keys are sent directly to the Semaphore API.
    type: dict
    required: true
    suboptions:
      name:
        description:
          - Human-readable display name for the extraction rule.
        type: str
      value_source:
        description:
          - Request source to read from.
          - Example values include C(body), C(headers), or C(query).
        type: str
      body_data_type:
        description:
          - Request body format when O(value.value_source=body).
        type: str
      key:
        description:
          - Key, header name, query parameter, or JSON path used to locate the value.
        type: str
      variable:
        description:
          - Destination variable name in Semaphore.
        type: str
      variable_type:
        description:
          - Destination variable bucket in Semaphore.
        type: str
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
- name: Update an extracted value on an integration
  ebdruplab.semaphoreui.project_integration_extraction_value_update:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    integration_id: 11
    extractvalue_id: 12
    value:
      name: "extract user id"
      value_source: "body"
      body_data_type: "json"
      key: "payload.user.id"
      variable: "USER_ID"
      variable_type: "environment"
"""

RETURN = r"""
extracted_value:
  description:
    - Updated extraction value object returned by the API.
    - When the API returns C(204 No Content), this contains the payload sent by the module.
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
        name=dict(type="str", required=False),
        value_source=dict(type="str", required=False),
        body_data_type=dict(type="str", required=False),
        key=dict(type="str", required=False),
        variable=dict(type="str", required=False),
        variable_type=dict(type="str", required=False),
    )
    manage_rule("value", fields, create=False)


if __name__ == "__main__":
    main()
