#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_refs
short_description: Find dependencies on a project resource
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "Use before deleting a resource. For matcher and extraction_value supply O(integration_id)."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: "ID of the project."
    type: int
    required: true
  resource:
    description: "Kind of referenced resource."
    type: str
    required: true
    choices: ["environment", "inventory", "key", "repository", "template", "integration", "secret_storage", "matcher", "extraction_value"]
  resource_id:
    description: "ID of the resource."
    type: int
    required: true
  integration_id:
    description: "ID of the integration."
    type: int
"""

EXAMPLES = r"""
- name: Find dependencies on a project resource
  ebdruplab.semaphoreui.project_refs:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    resource: repository
    resource_id: 1
  register: project_refs_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
refs:
  description: "Dependencies grouped by resource type."
  type: dict
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            resource=dict(
                type="str",
                required=True,
                choices=[
                    "environment",
                    "inventory",
                    "key",
                    "repository",
                    "template",
                    "integration",
                    "secret_storage",
                    "matcher",
                    "extraction_value",
                ],
            ),
            resource_id=dict(type="int", required=True),
            integration_id=dict(type="int"),
        ),
        required_if=[
            ["resource", "matcher", ["integration_id"]],
            ["resource", "extraction_value", ["integration_id"]],
        ],
    )
    paths = {
        "environment": "/project/{project_id}/environment/{resource_id}/refs",
        "inventory": "/project/{project_id}/inventory/{resource_id}/refs",
        "key": "/project/{project_id}/keys/{resource_id}/refs",
        "repository": "/project/{project_id}/repositories/{resource_id}/refs",
        "template": "/project/{project_id}/templates/{resource_id}/refs",
        "integration": "/project/{project_id}/integrations/{resource_id}/refs",
        "secret_storage": "/project/{project_id}/secret_storages/{resource_id}/refs",
        "matcher": "/project/{project_id}/integrations/{integration_id}/matchers/{resource_id}/refs",
        "extraction_value": "/project/{project_id}/integrations/{integration_id}/values/{resource_id}/refs",
    }
    api.read(paths[api.params["resource"]], "refs", dict)


if __name__ == "__main__":
    main()
