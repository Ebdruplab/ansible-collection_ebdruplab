#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_template_get
short_description: Get one Semaphore template
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "Get one Semaphore template using C(GET /project/{project_id}/templates/{template_id})."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: "ID of the project."
    type: int
    required: true
  template_id:
    description: "ID of the template."
    type: int
    required: true
"""

EXAMPLES = r"""
- name: Get one Semaphore template
  ebdruplab.semaphoreui.project_template_get:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    template_id: 1
  register: project_template_get_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
template:
  description: "Semaphore template."
  type: dict
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            template_id=dict(type="int", required=True),
        ),
    )
    api.read("/project/{project_id}/templates/{template_id}", "template", dict)


if __name__ == "__main__":
    main()
