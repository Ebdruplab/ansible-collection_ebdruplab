#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_resource_duplicates
short_description: Find project resources with duplicate names
version_added: "5.1.0"
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - "Groups IDs by exact case-sensitive name within each resource kind. Views use their title."
  - "Names are omitted unless explicitly requested. Duplicate IDs in a server response cause an error."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: ID of the project to inspect.
    type: int
    required: true
  resources:
    description:
      - Resource kinds to scan. An explicit list replaces the defaults.
      - Include C(integration) or C(schedule) to check those names as well.
      - The schedule scan includes both active and inactive schedules.
    type: list
    elements: str
    choices: [environment, inventory, key, repository, template, view, integration, schedule]
    default: [environment, inventory, key, repository, template, view]
  include_names:
    description: Include the matching names or titles in the report.
    type: bool
    default: false
"""

EXAMPLES = r"""
- name: "Find project resources with duplicate names"
  ebdruplab.semaphoreui.project_resource_duplicates:
    host: https://semaphore.example.org
    port: 443
    api_token: "{{ semaphore_api_token }}"
    project_id: 7
    resources: [inventory, repository, template]
  register: project_resource_duplicates_result

- name: Find duplicate integration and schedule names
  ebdruplab.semaphoreui.project_resource_duplicates:
    host: https://semaphore.example.org
    port: 443
    api_token: "{{ semaphore_api_token }}"
    project_id: 7
    resources: [integration, schedule]
  register: automation_duplicates
"""

RETURN = r"""
has_duplicates:
  description: "True when at least one group contains several IDs."
  type: bool
  returned: success
duplicates:
  description: "Groups with resource, sorted ids and optionally name."
  type: list
  elements: dict
  returned: success
"""

from ..module_utils.semaphore_audit import (
    LOOKUP_RESOURCES,
    NAMED,
    audit_client,
    duplicate_groups,
    project_records,
)


def named_ids(api, kind):
    field = "title" if kind == "view" else "name"
    for identifier, item in project_records(api, kind).items():
        name = item.get(field)
        if not isinstance(name, str):
            api.module.fail_json(msg=f"Missing or invalid {field} in the {kind} list.")
        yield name, identifier


def main():
    api = audit_client(
        resources={
            "type": "list",
            "elements": "str",
            "choices": list(LOOKUP_RESOURCES),
            "default": list(NAMED),
        },
        include_names={"type": "bool", "default": False},
    )
    if not api.params["resources"]:
        api.module.fail_json(msg="Supply at least one resource kind.")
    duplicates = []
    for kind in dict.fromkeys(api.params["resources"]):
        for name, ids in duplicate_groups(named_ids(api, kind)):
            group = {"resource": kind, "ids": sorted(ids)}
            if api.params["include_names"]:
                group["name"] = name
            duplicates.append(group)
    api.module.exit_json(changed=False, duplicates=duplicates, has_duplicates=bool(duplicates))


if __name__ == "__main__":
    main()
