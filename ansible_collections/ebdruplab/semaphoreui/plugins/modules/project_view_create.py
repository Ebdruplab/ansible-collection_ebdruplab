#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

from ..module_utils.semaphore_resources import create_api, create_if_missing

DOCUMENTATION = r"""
---
module: project_view_create
short_description: Create a view in Semaphore
version_added: "1.0.0"
description:
  - Creates a new view within a Semaphore project.
options:
  state:
    description:
      - C(present) creates only when there is no exact title match in this project.
      - Returns one existing match unchanged. Multiple matches fail.
      - C(create) always requests a new view, even if the title already exists.
    type: str
    choices: [present, create]
    default: present
  timeout:
    description: Socket timeout in seconds.
    type: int
    default: 30
  host:
    description:
      - Semaphore server URL including the scheme and excluding the port.
    type: str
    required: true
  port:
    description:
      - Port of the Semaphore server (e.g., 3000).
    type: int
    required: true
  project_id:
    description:
      - ID of the project to associate the view with.
    type: int
    required: true
  title:
    description:
      - Title of the view.
    type: str
    required: true
  position:
    description:
      - Optional position of the view.
    type: int
    required: false
    default: 0
  session_cookie:
    description:
      - Session cookie for authentication.
    type: str
    required: false
    no_log: true
  api_token:
    description:
      - API token for authentication.
    type: str
    required: false
    no_log: true
  validate_certs:
    description:
      - Whether to validate TLS certificates.
    type: bool
    required: false
    default: true
author:
  - "Kristian Ebdrup (@kris9854)"
"""

EXAMPLES = r"""
- name: Create a view in Semaphore
  ebdruplab.semaphoreui.project_view_create:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    state: present
    title: "My View"
    position: 1
"""

RETURN = r"""
view:
  description: The created or existing view.
  type: dict
  returned: success
"""

def main():
    api = create_api(title=dict(type="str", required=True), position=dict(type="int", default=0))
    payload = {key: api.params[key] for key in ("title", "project_id", "position")}
    view, status = create_if_missing(api, "view", payload)
    api.module.exit_json(changed=True, status=status, view=view)


if __name__ == "__main__":
    main()
