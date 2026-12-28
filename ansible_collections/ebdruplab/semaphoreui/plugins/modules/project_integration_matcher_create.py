#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: project_integration_matcher_create
short_description: Create a matcher for a Semaphore project integration
version_added: "2.0.0"
description:
  - Adds a matcher rule to an existing integration under a Semaphore project.
  - A matcher inspects an incoming request or payload and determines whether to trigger the linked template.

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
      - Base URL of the Semaphore server including scheme (e.g. C(http://localhost)).
    type: str
    required: true
  port:
    description:
      - Port where the Semaphore API is exposed (e.g. C(3000)).
    type: int
    required: true
  project_id:
    description:
      - ID of the project the integration belongs to.
    type: int
    required: true
  integration_id:
    description:
      - ID of the integration to attach the matcher to.
    type: int
    required: true
  matcher:
    description:
      - Matcher definition to create.
    type: dict
    required: true
    suboptions:
      name:
        description:
          - Human-friendly matcher name.
        type: str
        required: true
      match_type:
        description:
          - Location to match such as C(body), C(header), or C(query).
        type: str
        required: true
      method:
        description:
          - Match method such as C(equals), C(contains), or C(regex).
        type: str
        required: true
      body_data_type:
        description:
          - Data type for body matching, e.g. C(json) or C(text).
          - Only relevant when C(match_type=body).
        type: str
      key:
        description:
          - Key or path to inspect (e.g. JSON path, header key, or query key).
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
- name: Only trigger the integration for the main branch
  ebdruplab.semaphoreui.project_integration_matcher_create:
    host: https://semaphore.example.org
    port: 443
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    integration_id: 10
    matcher:
      name: Check branch
      match_type: header
      method: equals
      key: X-Branch
      value: main
"""

RETURN = r"""
matcher:
  description: Newly created integration matcher.
  type: dict
  returned: success outside check mode
status:
  description: HTTP status code.
  type: int
  returned: success outside check mode
"""

from ..module_utils.semaphore_integration import manage_rule


def main():
    fields = dict(
        name=dict(type="str", required=True),
        match_type=dict(type="str", required=True),
        method=dict(type="str", required=True),
        body_data_type=dict(type="str", required=False),
        key=dict(type="str", required=False),
        value=dict(type="str", required=False),
    )
    manage_rule("matcher", fields, create=True)


if __name__ == "__main__":
    main()
