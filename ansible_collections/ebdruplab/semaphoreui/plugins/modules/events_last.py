#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: events_last
short_description: Get last 200 events from Semaphore
version_added: "1.0.0"
description:
  - Fetches the last 200 events related to Semaphore and projects the user is part of.
options:
  host:
    description:
      - The URL or IP address of the Semaphore server.
    required: true
    type: str
  port:
    description:
      - The port on which the Semaphore API is running.
    required: true
    type: int
  session_cookie:
    description:
      - Session cookie used for authentication.
    required: false
    type: str
    no_log: true
  api_token:
    description:
      - API token used for authentication.
    required: false
    type: str
    no_log: true
  validate_certs:
    description:
      - Whether to validate TLS certificates.
    required: false
    type: bool
    default: true
author:
  - "Kristian Ebdrup (@kris9854)"
"""

EXAMPLES = r"""
- name: Fetch last 200 events
  ebdruplab.semaphoreui.events_last:
    host: http://localhost
    port: 3000
    api_token: "abcd1234"
"""

RETURN = r"""
events:
  description: List of the last 200 events retrieved from Semaphore.
  returned: success
  type: list
  elements: dict
  sample:
    - id: 42
      type: project_created
      project_id: 5
      message: Project created successfully
"""

from ..module_utils.semaphore_read import get_json, read_module


def main():
    module = read_module()
    events = get_json(module, "/events/last")
    module.exit_json(changed=False, events=events)


if __name__ == "__main__":
    main()
