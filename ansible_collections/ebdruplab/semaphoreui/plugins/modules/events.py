#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: events
short_description: Get events from Semaphore
version_added: "1.0.0"
description:
  - Retrieves events related to Semaphore and projects accessible to the user.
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
  last_only:
    description:
      - Whether to only fetch the last 200 events.
    required: false
    type: bool
    default: false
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
- name: Fetch all events
  ebdruplab.semaphoreui.events:
    host: http://localhost
    port: 3000
    api_token: "abcd1234"

- name: Fetch last 200 events
  ebdruplab.semaphoreui.events:
    host: http://localhost
    port: 3000
    api_token: "abcd1234"
    last_only: true
"""

RETURN = r"""
events:
  description: List of events retrieved from Semaphore.
  returned: success
  type: list
  elements: dict
  sample:
    - id: 12
      type: task_finished
      project_id: 1
      message: Task completed
"""

from ..module_utils.semaphore_read import get_json, read_module


def main():
    module = read_module(last_only=dict(type="bool", default=False))
    path = "/events/last" if module.params["last_only"] else "/events"
    events = get_json(module, path, empty_list=True)
    module.exit_json(changed=False, events=events)


if __name__ == "__main__":
    main()
