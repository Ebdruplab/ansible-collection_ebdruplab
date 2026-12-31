#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: project_view_get
short_description: Get a specific view from a Semaphore project
version_added: "1.0.0"
description:
  - Retrieves a view object by its ID within a given project in Semaphore.
options:
  host:
    description:
      - Hostname or IP of the Semaphore server (excluding protocol).
    type: str
    required: true
  port:
    description:
      - Port of the Semaphore server (e.g., 3000).
    type: int
    required: true
  project_id:
    description:
      - ID of the project containing the view.
    type: int
    required: true
  view_id:
    description:
      - ID of the view to retrieve.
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
  validate_certs:
    description:
      - Whether to validate TLS certificates.
    type: bool
    default: true
author:
  - "Kristian Ebdrup (@kris9854)"
"""

EXAMPLES = r"""
- name: Get a view from a project
  ebdruplab.semaphoreui.project_view_get:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    view_id: 10
"""

RETURN = r"""
view:
  description: The view object retrieved from the project.
  type: dict
  returned: success
"""

from ..module_utils.semaphore_read import get_json, read_module


def main():
    module = read_module(
        project_id=dict(type="int", required=True),
        view_id=dict(type="int", required=True),
    )
    view = get_json(module, "/project/{project_id}/views/{view_id}")
    module.exit_json(changed=False, view=view)


if __name__ == "__main__":
    main()
