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
    choices: [environment, inventory, key, repository, template, view]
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

RESOURCES = {
    "environment": "environment",
    "inventory": "inventory",
    "key": "keys",
    "repository": "repositories",
    "template": "templates",
    "view": "views",
}


def main():
    api = Semaphore(
        {
            "project_id": {"type": "int", "required": True},
            "resource": {"type": "str", "required": True, "choices": list(RESOURCES)},
            "name": {"type": "str", "required": True},
        },
        sensitive=True,
    )
    params = api.params
    if params["project_id"] <= 0 or not params["name"].strip():
        api.module.fail_json(msg="Supply a positive project ID and a non-empty name.")
    path = "/project/{project_id}/" + RESOURCES[params["resource"]]
    records, status, _ = api.fetch(path, list)
    field = "title" if params["resource"] == "view" else "name"
    if any(not isinstance(item, dict) or not isinstance(item.get(field), str) for item in records):
        api.module.fail_json(msg="Unexpected resource list from Semaphore.", status=status)
    ids = [item.get("id") for item in records if item[field] == params["name"]]
    if len(ids) > 1:
        api.module.fail_json(msg="Several resources have this name. Select an explicit ID.", status=status)
    if not ids:
        api.module.exit_json(changed=False, found=False, status=status)
    if type(ids[0]) is not int or ids[0] <= 0:
        api.module.fail_json(msg="The matching resource has no valid ID.", status=status)
    api.module.exit_json(changed=False, found=True, resource_id=ids[0], status=status)


if __name__ == "__main__":
    main()
