#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

from ..module_utils.semaphore_resources import create_api, create_if_missing

DOCUMENTATION = r'''
---
module: project_repository_create
short_description: Create a repository in a Semaphore project
version_added: "1.0.0"
description:
  - Sends a POST request to Semaphore to create a new repository under a specific project.
options:
  state:
    description:
      - C(present) creates only when there is no exact name match in this project.
      - Returns one existing match unchanged. Multiple matches fail.
      - C(create) always requests a new repository, even if the name already exists.
    type: str
    choices: [present, create]
    default: present
  timeout:
    description: Socket timeout in seconds.
    type: int
    default: 30
  host:
    description:
      - Hostname (including protocol) of the Semaphore server.
    type: str
    required: true
  port:
    description:
      - Port on which Semaphore is running.
    type: int
    required: true
  session_cookie:
    description:
      - Session cookie used for authentication.
    type: str
    required: false
    no_log: true
  api_token:
    description:
      - API token used for authentication.
    type: str
    required: false
    no_log: true
  project_id:
    description:
      - ID of the project in which to create the repository.
    type: int
    required: true
  repository:
    description:
      - Repository details to create.
    type: dict
    required: true
    suboptions:
      name:
        description: Name of the repository.
        type: str
        required: true
      git_url:
        description: Git URL of the repository.
        type: str
        required: true
      git_branch:
        description: Branch to use.
        type: str
        required: true
      ssh_key_id:
        description: ID of the SSH key to associate with the repository.
        type: int
        required: true
  validate_certs:
    description:
      - Whether to validate TLS certificates.
    type: bool
    default: true
author:
  - "Kristian Ebdrup (@kris9854)"
'''

EXAMPLES = r'''
- name: Create a project repository
  ebdruplab.semaphoreui.project_repository_create:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    state: present
    repository:
      name: "MyRepo"
      git_url: "git@example.com"
      git_branch: "main"
      ssh_key_id: 2
'''

RETURN = r'''
repository:
  description: The created or existing repository.
  returned: success
  type: dict
'''

def main():
    api = create_api(repository=dict(type="dict", required=True))
    repo = api.params["repository"]
    fields = ("name", "git_url", "git_branch", "ssh_key_id")
    for field in fields:
        if repo.get(field) is None:
            api.module.fail_json(msg=f"Missing required field repository.{field}.")
    payload = {k: repo[k] for k in fields}
    try:
        payload["ssh_key_id"] = int(repo["ssh_key_id"])
    except (ValueError, TypeError):
        api.module.fail_json(msg="Invalid ssh_key_id. Supply an integer.")
    payload.update(id=0, project_id=api.params["project_id"])
    result, status = create_if_missing(api, "repository", payload)
    api.module.exit_json(changed=True, status=status, repository=result)


if __name__ == "__main__":
    main()
