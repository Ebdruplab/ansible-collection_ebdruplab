#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: project_view_update
short_description: Update a Semaphore project view
version_added: "2.0.1"
description:
  - Preserve omitted fields and write only when the requested settings differ.
  - Updates an existing view via PUT /api/project/{project_id}/views/{view_id}.
  - Sends matching C(id) and C(project_id) in the body (strict API requires this).
options:
  timeout:
    description: HTTP request timeout in seconds.
    type: int
    default: 30
  host:
    description: Base URL (scheme + host), e.g. http://localhost
    type: str
    required: true
  port:
    description: API port, e.g. 3000
    type: int
    required: true
  project_id:
    description: Project ID
    type: int
    required: true
  view_id:
    description: View ID to update
    type: int
    required: true
  title:
    description: View title
    type: str
  position:
    description: Optional position
    type: int
    required: false
  session_cookie:
    description: Session cookie for auth (use this or api_token)
    type: str
    required: false
    no_log: true
  api_token:
    description: API token for auth (use this or session_cookie)
    type: str
    required: false
    no_log: true
  validate_certs:
    description: Validate TLS certificates
    type: bool
    default: true
author:
  - "Kristian Ebdrup (@kris9854)"
"""

EXAMPLES = r"""
- name: Update a view
  ebdruplab.semaphoreui.project_view_update:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    view_id: 10
    title: "Examples"
    position: 0
"""

RETURN = r"""
status:
  description: HTTP status code (204 on success)
  type: int
  returned: always
view:
  description: Updated view object if server returns a body; empty on 204
  type: dict
  returned: success
"""

from ..module_utils.semaphore_endpoint import Semaphore
from ..module_utils.semaphore_resources import update_resource


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            view_id=dict(type="int", required=True),
            title=dict(type="str"),
            position=dict(type="int"),
        ),
    )
    desired = {k: api.params[k] for k in ("title", "position") if api.params[k] is not None}
    if not desired:
        api.module.fail_json(msg="Supply a view title or position.")
    fields = ("title", "position", "hidden", "type", "filter", "sort_column", "sort_reverse")
    update_resource(api, "view", desired, fields, required=("title",))


if __name__ == "__main__":
    main()
