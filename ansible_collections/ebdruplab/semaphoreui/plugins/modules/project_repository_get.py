#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r'''
---
module: project_repository_get
short_description: Retrieve a specific repository from a Semaphore project
version_added: "1.0.0"
description:
  - Fetches details of a single repository resource within a given Semaphore project.
options:
  host:
    description:
      - Hostname or IP (including protocol) of the Semaphore server.
    type: str
    required: true
  port:
    description:
      - Port number on which the Semaphore server is listening.
    type: int
    required: true
  project_id:
    description:
      - ID of the project containing the repository.
    type: int
    required: true
  repository_id:
    description:
      - ID of the repository to retrieve.
    type: int
    required: true
  session_cookie:
    description:
      - Authentication cookie returned by the login module.
    type: str
    required: false
    no_log: true
  api_token:
    description:
      - Bearer token for API authentication.
    type: str
    required: false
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
- name: Get a specific repository
  ebdruplab.semaphoreui.project_repository_get:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    repository_id: 42
  register: repository_data

- name: Dump repository
  debug:
    var: repository_data.repository
'''

RETURN = r'''
repository:
  description: Details of the requested repository.
  type: dict
  returned: success
status:
  description: HTTP status code returned by the API.
  type: int
  returned: always
'''

from ..module_utils.semaphore_read import get_json, read_module


def main():
    module = read_module(
        project_id=dict(type="int", required=True),
        repository_id=dict(type="int", required=True),
    )
    repository = get_json(module, "/project/{project_id}/repositories/{repository_id}")
    module.exit_json(changed=False, repository=repository, status=200)


if __name__ == "__main__":
    main()
