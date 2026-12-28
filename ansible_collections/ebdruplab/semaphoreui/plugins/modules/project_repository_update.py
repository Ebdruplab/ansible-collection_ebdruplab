#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r'''
---
module: project_repository_update
short_description: Update a repository in a Semaphore project
version_added: "1.0.0"
description:
  - Preserve omitted fields and write only when the requested settings differ.
  - Updates an existing repository for a specified Semaphore project.
  - Ensures the body contains C(id) and C(project_id) matching the URL params to satisfy strict API servers.
options:
  timeout:
    description: HTTP request timeout in seconds.
    type: int
    default: 30
  host:
    type: str
    required: true
    description: Hostname or IP of the Semaphore server (with http/https).
  port:
    type: int
    required: true
    description: Port on which Semaphore is running.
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
  repository_id:
    type: int
    required: true
    description: ID of the repository to update.
  repository:
    type: dict
    required: true
    description: Repository fields to update.
    suboptions:
      name:
        type: str
        description: Human-readable name of the repository.
      git_url:
        type: str
        description: Git URL for the repository (SSH or HTTPS).
      git_branch:
        type: str
        description: Default branch to use when running tasks (e.g., C(main)).
      ssh_key_id:
        type: int
        description: ID of the SSH key stored in Semaphore to use for Git access.
  validate_certs:
    type: bool
    default: true
    description: Whether to validate TLS certificates.
author:
  - "Kristian Ebdrup (@kris9854)"
'''

EXAMPLES = r'''
- name: Update a repository
  ebdruplab.semaphoreui.project_repository_update:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    repository_id: 123
    repository:
      name: "Updated Repo"
      git_url: "git@example.com"
      git_branch: "main"
      ssh_key_id: 0
'''

RETURN = r'''
repository:
  description: The updated repository object returned by the API (empty when 204).
  type: dict
  returned: success
status:
  description: HTTP status code.
  type: int
  returned: always
'''

from ..module_utils.semaphore_endpoint import Semaphore
from ..module_utils.semaphore_resources import update_resource


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            repository_id=dict(type="int", required=True),
            repository=dict(type="dict", required=True),
        ),
        sensitive=True,
    )
    fields = ("name", "git_url", "git_branch", "ssh_key_id")
    repository = api.params["repository"]
    desired = {k: repository[k] for k in fields if repository.get(k) is not None}
    if not desired:
        api.module.fail_json(msg="Supply at least one repository setting.")
    if "ssh_key_id" in desired:
        try:
            desired["ssh_key_id"] = int(desired["ssh_key_id"])
        except (ValueError, TypeError):
            api.module.fail_json(msg="repository.ssh_key_id must be an integer.")
    update_resource(api, "repository", desired, (*fields, "monorepo"), required=fields)


if __name__ == "__main__":
    main()
