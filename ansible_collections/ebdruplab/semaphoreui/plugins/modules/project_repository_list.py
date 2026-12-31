#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r'''
---
module: project_repository_list
short_description: List repositories in a Semaphore project
version_added: "1.0.0"
description:
  - Retrieves a list of all repositories configured under a specific Semaphore project.
options:
  host:
    type: str
    required: true
    description: Hostname or IP of the Semaphore server (including http or https).
  port:
    type: int
    required: true
    description: Port on which the Semaphore API is accessible.
  session_cookie:
    type: str
    required: false
    no_log: true
    description: Session cookie for authentication.
  api_token:
    type: str
    required: false
    no_log: true
    description: API token for authentication.
  project_id:
    type: int
    required: true
    description: ID of the Semaphore project.
  sort:
    type: str
    required: false
    choices: ["name", "git_url"]
    description: Field to sort the results by.
  order:
    type: str
    required: false
    choices: ["asc", "desc"]
    description: Sort order.
  validate_certs:
    type: bool
    default: true
    description: Whether to validate TLS certificates.
author:
  - "Kristian Ebdrup (@kris9854)"
'''

EXAMPLES = r'''
- name: List repositories in a project
  ebdruplab.semaphoreui.project_repository_list:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    sort: name
    order: asc
'''

RETURN = r'''
repositories:
  description: List of project repositories
  returned: success
  type: list
  elements: dict
'''

from ..module_utils.semaphore_read import get_json, read_module


def main():
    module = read_module(
        project_id=dict(type="int", required=True),
        sort=dict(type="str", choices=["name", "git_url"]),
        order=dict(type="str", choices=["asc", "desc"]),
    )
    repositories = get_json(module, "/project/{project_id}/repositories", empty_list=True)
    module.exit_json(changed=False, repositories=repositories)


if __name__ == "__main__":
    main()
