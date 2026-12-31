#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_resource_unused
short_description: Find resources without reported Semaphore references
version_added: "5.1.0"
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - "Lists one resource kind and requests its reference groups in ascending ID order. Use O(after_id) to continue the scan."
  - "Candidates may still be used by playbooks, external callers or resources hidden by permissions. Review manually before any deletion."
  - "Fails on incomplete or unrecognized reference results. Makes at most one list request and O(limit) reference requests."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: ID of the project to inspect.
    type: int
    required: true
  resource:
    description: Kind of resource to inspect.
    type: str
    required: true
    choices: [environment, inventory, key, repository]
  limit:
    description: Maximum number of resources to check per call, between 1 and 100.
    type: int
    default: 25
  after_id:
    description: Skip IDs less than or equal to this value.
    type: int
    default: 0
"""

EXAMPLES = r"""
- name: "Find resources without reported Semaphore references"
  ebdruplab.semaphoreui.project_resource_unused:
    host: https://semaphore.example.org
    port: 443
    api_token: "{{ semaphore_api_token }}"
    project_id: 7
    resource: inventory
    limit: 10
  register: project_resource_unused_result
"""

RETURN = r"""
unused_ids:
  description: "IDs with no visible references in this batch."
  type: list
  elements: int
  returned: success
checked_ids:
  description: "All IDs checked in this batch."
  type: list
  elements: int
  returned: success
has_more:
  description: "Whether more IDs remain after this batch."
  type: bool
  returned: success
next_after_id:
  description: "Cursor for the next request, unchanged on an empty page."
  type: int
  returned: success
"""

from heapq import nsmallest

from ..module_utils.semaphore_audit import (
    PROJECT,
    ROUTES,
    audit_client,
    project_records,
)

# All four resource kinds use ObjectReferrers. Newer servers include extra groups.
CORE_GROUPS = {"templates", "inventories", "repositories", "integrations", "schedules", "access_keys"}


def main():
    api = audit_client(
        resource={
            "type": "str",
            "required": True,
            "choices": ["environment", "inventory", "key", "repository"],
        },
        limit={"type": "int", "default": 25},
        after_id={"type": "int", "default": 0},
    )
    kind, limit, cursor = (api.params[key] for key in ("resource", "limit", "after_id"))
    if not 1 <= limit <= 100 or cursor < 0:
        api.module.fail_json(msg="Supply a limit from 1 to 100 and a non-negative after_id.")
    # Keep one extra ID for has_more without sorting the entire project.
    candidates = (identifier for identifier in project_records(api, kind, fields=()) if identifier > cursor)
    pending = nsmallest(limit + 1, candidates)
    checked = pending[:limit]
    unused = []
    for identifier in checked:
        refs, status, _ = api.fetch(PROJECT + ROUTES[kind] + f"/{identifier}/refs", dict)
        if (
            status != 200
            or not CORE_GROUPS.issubset(refs)
            or any(value is not None and not isinstance(value, list) for value in refs.values())
        ):
            api.module.fail_json(msg="Unexpected or incomplete reference groups.", status=status)
        if not any(refs.values()):
            unused.append(identifier)
    api.module.exit_json(
        changed=False,
        unused_ids=unused,
        checked_ids=checked,
        has_more=len(pending) > limit,
        next_after_id=checked[-1] if checked else cursor,
    )


if __name__ == "__main__":
    main()
