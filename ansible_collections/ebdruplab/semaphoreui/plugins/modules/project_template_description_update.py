#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_template_description_update
short_description: Set a template description without replacing the template
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "Set a template description without replacing the template."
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
  description:
    description: "Desired text. Supply an empty string to clear it."
    type: str
    required: true
"""

EXAMPLES = r"""
- name: Set a template description without replacing the template
  ebdruplab.semaphoreui.project_template_description_update:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    template_id: 1
    description: Weekly inventory checks
  register: project_template_description_update_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            template_id=dict(type="int", required=True),
            description=dict(type="str", required=True),
        ),
    )
    api.set_field(
        "PUT", "/project/{project_id}/templates/{template_id}/description", "description", default=""
    )


if __name__ == "__main__":
    main()
