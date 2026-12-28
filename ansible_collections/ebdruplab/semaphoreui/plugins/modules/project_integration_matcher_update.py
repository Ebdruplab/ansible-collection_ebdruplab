#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: project_integration_matcher_update
short_description: Update a Semaphore integration matcher
version_added: "2.0.0"
description:
  - Read the current configuration, preserve omitted fields and skip unchanged writes.
  - Updates an existing matcher on a project integration.

options:
  timeout:
    description: HTTP request timeout in seconds.
    type: int
    default: 30
  host:
    description:
      - Base URL of the Semaphore server including scheme, for example C(http://localhost).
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
      - ID of the integration that owns the matcher.
    type: int
    required: true
  matcher_id:
    description:
      - ID of the matcher to update.
    type: int
    required: true
  matcher:
    description:
      - Fields to update. Some Semaphore versions may require the full object.
    type: dict
    required: true
    suboptions:
      name:
        description:
          - New human-readable name for the matcher.
        type: str
      match_type:
        description:
          - Where to match, for example C(body), C(headers), or C(query).
        type: str
      method:
        description:
          - Match method, for example C(equals), C(contains), or C(regex).
        type: str
      body_data_type:
        description:
          - Body data type when C(match_type=body), for example C(json) or C(text).
        type: str
      key:
        description:
          - Key/path to inspect (JSON path/pointer, header name, or query key).
        type: str
      value:
        description:
          - Value to compare against.
        type: str
  session_cookie:
    description:
      - Session cookie for authentication. Use this or C(api_token).
    type: str
    required: false
    no_log: true
  api_token:
    description:
      - Bearer token for authentication. Use this or C(session_cookie).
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
- name: Update a matcher
  ebdruplab.semaphoreui.project_integration_matcher_update:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    integration_id: 11
    matcher_id: 13
    matcher:
      name: "deploy"
      match_type: "body"
      method: "equals"
      body_data_type: "json"
      key: "action"
      value: "deploy"
  register: matcher_update_result
"""

RETURN = r"""
matcher:
  description:
    - Server response (if any) or the request payload when the API returns C(204 No Content).
  type: dict
  returned: success
status:
  description:
    - HTTP status code. C(204) is expected on success.
  type: int
  returned: always
changed:
  description:
    - Whether the matcher was updated.
  type: bool
  returned: always
"""

from ..module_utils.semaphore_integration import manage_rule


def main():
    fields = dict(
        name=dict(type="str"),
        match_type=dict(type="str"),
        method=dict(type="str"),
        body_data_type=dict(type="str"),
        key=dict(type="str"),
        value=dict(type="str"),
    )
    manage_rule("matcher", fields, create=False)


if __name__ == "__main__":
    main()
