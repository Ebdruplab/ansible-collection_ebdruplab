#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

from ..module_utils.semaphore_endpoint import Semaphore

DOCUMENTATION = r"""
---
module: project_integration_extraction_get
short_description: Get one integration extraction or list extractions
version_added: "2.0.0"
description:
  - Supply O(value_id) to get one item. Omit it to preserve the list response.

options:
  value_id:
    description: ID of the extraction to retrieve.
    type: int
    version_added: "5.0.0"
    aliases: [extractvalue_id]
  timeout:
    description: Socket timeout in seconds.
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
      - ID of the integration whose extracted values should be listed.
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
- name: Get extraction values (session)
  ebdruplab.semaphoreui.project_integration_extraction_get:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    integration_id: 11
  register: extraction_list

- name: Get extraction values (token)
  ebdruplab.semaphoreui.project_integration_extraction_get:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    integration_id: 11
  register: extraction_list
"""

RETURN = r"""
extraction:
  description: The requested extraction.
  type: dict
  returned: when O(value_id) is specified
extractions:
  description: List of integration extractions.
  type: list
  returned: when O(value_id) is omitted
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
            value_id=dict(type="int", aliases=["extractvalue_id"]),
        )
    )
    path = "/project/{project_id}/integrations/{integration_id}/values"
    if api.params["value_id"] is None:
        api.read(path, "extractions", list)
    else:
        api.read(path + "/{value_id}", "extraction", dict)


if __name__ == "__main__":
    main()
