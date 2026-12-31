#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: project_integration_matcher_list
short_description: List matchers for a Semaphore integration
version_added: "2.0.0"
description:
  - Retrieves all matcher rules linked to a given integration in a Semaphore project.

options:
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
      - ID of the integration whose matchers should be listed.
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
- name: List integration matchers
  ebdruplab.semaphoreui.project_integration_matcher_list:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    integration_id: 11
  register: matcher_list

- name: Show matcher count
  ansible.builtin.debug:
    msg: "Found {{ matcher_list.matchers | length }} matcher(s)."
"""

RETURN = r"""
matchers:
  description:
    - List of matcher objects returned by the API.
  type: list
  returned: success
status:
  description:
    - HTTP status code (200 on success).
  type: int
  returned: always
"""

import json

from ..module_utils.semaphore_read import get_text, read_module


def main():
    module = read_module(
        project_id=dict(type="int", required=True),
        integration_id=dict(type="int", required=True),
    )
    body = get_text(
        module, "/project/{project_id}/integrations/{integration_id}/matchers", accept="application/json"
    )
    try:
        matchers = json.loads(body)
    except ValueError:
        matchers = {"raw": body}
    module.exit_json(changed=False, matchers=matchers, status=200)


if __name__ == "__main__":
    main()
