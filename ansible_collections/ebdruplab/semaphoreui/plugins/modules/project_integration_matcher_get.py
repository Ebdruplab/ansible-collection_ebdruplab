#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

from ..module_utils.semaphore_endpoint import Semaphore

DOCUMENTATION = r"""
---
module: project_integration_matcher_get
short_description: Get one integration matcher or list matchers
version_added: "2.0.0"
description:
  - Supply O(matcher_id) to get one item. Omit it to preserve the list response.

options:
  matcher_id:
    description: ID of the matcher to retrieve.
    type: int
    version_added: "5.0.0"
  timeout:
    description: Socket timeout in seconds.
    type: int
    default: 30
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
- name: Get matchers for an integration
  ebdruplab.semaphoreui.project_integration_matcher_get:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    integration_id: 11
  register: matcher_result

- name: Show matcher count
  ansible.builtin.debug:
    msg: "Found {{ matcher_result.matchers | length }} matcher(s)."
"""

RETURN = r"""
matcher:
  description: The requested matcher.
  type: dict
  returned: when O(matcher_id) is specified
matchers:
  description: List of integration matchers.
  type: list
  returned: when O(matcher_id) is omitted
status:
  description: HTTP status code.
  type: int
  returned: success
"""


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            integration_id=dict(type="int", required=True),
            matcher_id=dict(type="int"),
        )
    )
    path = "/project/{project_id}/integrations/{integration_id}/matchers"
    if api.params["matcher_id"] is None:
        api.read(path, "matchers", list)
    else:
        api.read(path + "/{matcher_id}", "matcher", dict)


if __name__ == "__main__":
    main()
