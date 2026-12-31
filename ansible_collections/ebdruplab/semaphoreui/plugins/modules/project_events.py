#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: project_events
short_description: Get events related to a specific Semaphore project
version_added: "1.0.0"
description:
  - Retrieves the list of events for the specified Semaphore project.
options:
  host:
    description:
      - Hostname or IP address of the Semaphore server (including protocol).
    required: true
    type: str
  port:
    description:
      - Port on which the Semaphore API is accessible.
    required: true
    type: int
  project_id:
    description:
      - ID of the Semaphore project for which to fetch events.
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
      - Bearer token for authentication.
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
- name: Fetch events for a project
  ebdruplab.semaphoreui.project_events:
    host: http://localhost
    port: 3000
    project_id: 1
    api_token: "abcd1234"
"""

RETURN = r"""
events:
  description: List of events related to the specified project.
  returned: always
  type: list
  elements: dict
"""

from ..module_utils.semaphore_read import get_json, read_module


def main():
    module = read_module(project_id=dict(type="int", required=True))
    events = get_json(module, "/project/{project_id}/events")
    if not isinstance(events, list):
        module.fail_json(msg="Expected a list of events from Semaphore.")
    module.exit_json(changed=False, events=events)


if __name__ == "__main__":
    main()
