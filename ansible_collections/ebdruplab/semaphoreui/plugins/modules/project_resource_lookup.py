#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_resource_lookup
short_description: Resolve a project resource name to a unique ID
notes:
  - Introduced in ebdruplab.semaphoreui 5.0.1.
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - Look up an exact, case-sensitive name within a project before using an ID-based module.
  - Returns C(found=false) for a missing name and fails if multiple records match.
  - Only returns the ID and lookup status. No key material or resource contents are returned.
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: ID of the project to search.
    type: int
    required: true
  resource:
    description: Kind of resource to look up.
    type: str
    choices: [environment, integration, inventory, key, repository, schedule, template, view]
    required: true
  name:
    description: Exact resource name or view title.
    type: str
    required: true
"""

EXAMPLES = r"""
- name: Find the production inventory
  ebdruplab.semaphoreui.project_resource_lookup:
    host: https://semaphore.example.org
    port: 443
    api_token: "{{ semaphore_api_token }}"
    project_id: 7
    resource: inventory
    name: Production
  register: production
  failed_when: not production.found
"""

RETURN = r"""
found:
  description: Whether there was a unique match.
  type: bool
  returned: success
resource_id:
  description: ID of the matching resource.
  type: int
  returned: when found
status:
  description: HTTP status code.
  type: int
  returned: success
"""

from ..module_utils.semaphore_endpoint import Semaphore
from ..module_utils.semaphore_resources import LOOKUP_RESOURCES, find_unique


def main():
    api = Semaphore(
        {
            "project_id": {"type": "int", "required": True},
            "resource": {"type": "str", "required": True, "choices": sorted(LOOKUP_RESOURCES)},
            "name": {"type": "str", "required": True},
        },
        sensitive=True,
    )
    params = api.params
    item = find_unique(api, params["resource"], params["name"])
    if item is None:
        api.module.exit_json(changed=False, found=False, status=200)
    api.module.exit_json(changed=False, found=True, resource_id=item["id"], status=200)


if __name__ == "__main__":
    main()
