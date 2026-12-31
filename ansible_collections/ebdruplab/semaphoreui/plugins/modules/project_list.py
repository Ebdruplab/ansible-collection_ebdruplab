#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r'''
---
module: project_list
short_description: Retrieve list of projects from Semaphore UI
version_added: "1.0.0"
description:
  - Retrieves the list of all projects using either a session cookie or API token.
options:
  host:
    description:
      - The host of the Semaphore API (e.g. http://localhost).
    required: true
    type: str
  port:
    description:
      - The port of the Semaphore API (e.g. 3000).
    required: true
    type: int
  session_cookie:
    description:
      - Session cookie obtained from login module (e.g. semaphore=abc123).
    required: false
    type: str
    no_log: true
  api_token:
    description:
      - API token string for bearer authentication.
    required: false
    type: str
    no_log: true
  validate_certs:
    description:
      - Whether to validate SSL certificates.
    type: bool
    default: true
author:
  - "Kristian Ebdrup (@kris9854)"
'''

EXAMPLES = r'''
- name: Get projects using session cookie
  ebdruplab.semaphoreui.project_list:
    host: http://localhost
    port: 3000
    session_cookie: "semaphore=abc123"

- name: Get projects using API token
  ebdruplab.semaphoreui.project_list:
    host: http://localhost
    port: 3000
    api_token: "abcd.1234.yourtoken"
'''

RETURN = r'''
projects:
  description: List of projects returned by Semaphore.
  type: list
  elements: dict
  returned: always
'''

from ..module_utils.semaphore_read import get_json, read_module


def main():
    module = read_module()
    projects = get_json(module, "/projects")
    module.exit_json(changed=False, projects=projects)


if __name__ == "__main__":
    main()
