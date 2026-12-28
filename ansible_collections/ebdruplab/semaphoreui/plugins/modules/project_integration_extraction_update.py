#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: project_integration_extraction_update
short_description: Update an extracted value rule on a Semaphore integration
version_added: "2.0.0"
description:
  - Read the current configuration, preserve omitted fields and skip unchanged writes.
  - Update one or more fields of an existing Integration Extracted Value
    attached to a Semaphore project integration.

options:
  timeout:
    description: HTTP request timeout in seconds.
    type: int
    default: 30
  host:
    description:
      - Base URL of the Semaphore server (e.g. C(http://localhost)).
    type: str
    required: true
  port:
    description:
      - Port where the Semaphore API is exposed (e.g. C(3000)).
    type: int
    required: true
  project_id:
    description:
      - ID of the project that owns the integration.
    type: int
    required: true
  integration_id:
    description:
      - ID of the integration that the extracted value belongs to.
    type: int
    required: true
  extractvalue_id:
    aliases: [value_id]
    description:
      - ID of the extracted value to update.
    type: int
    required: true
  extraction:
    description:
      - Fields to update. Provide at least one.
    type: dict
    required: true
    suboptions:
      name:
        description:
          - Human-readable name of the extracted value rule.
        type: str
      value_source:
        description:
          - Where to read the value from in the incoming request.
        type: str
      body_data_type:
        description:
          - Data type of the request body when C(value_source=body).
        type: str
      key:
        description:
          - Key or path to extract (e.g. C(result.id) for JSON body, or a header/query key).
        type: str
      variable:
        description:
          - Variable name to store the extracted value under.
        type: str
      variable_type:
        description:
          - Target variable bucket.
        type: str
  session_cookie:
    description:
      - Session cookie for authentication. Use this or C(api_token).
    type: str
    required: false
    no_log: true
  api_token:
    description:
      - Bearer API token for authentication. Use this or C(session_cookie).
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
- name: Update an integration extract value (rename and change key)
  ebdruplab.semaphoreui.project_integration_extraction_update:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    integration_id: 11
    extractvalue_id: 12
    extraction:
      name: "extract deployment id"
      key: "result.id"
"""

RETURN = r"""
status:
  description:
    - HTTP status code (C(204) on success, some servers may return C(200) with body).
  type: int
  returned: always
extraction:
  description:
    - The updated object if returned by the API, otherwise the sent payload.
  type: dict
  returned: success
changed:
  description:
    - Whether an update was performed.
  type: bool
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
    manage_rule("extraction", fields, create=False)


if __name__ == "__main__":
    main()
