#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_member_audit
short_description: Audit project role assignments by user ID
version_added: "5.1.0"
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - "Returns direct and mapped role slugs without user profiles, identity provider names or directory groups."
  - "Supports legacy single-role members. Role counts include each matching user once per role, even if a role is granted by multiple sources."
  - "The report covers visible project membership. Global permissions and object-specific grants are outside its scope."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: ID of the project to inspect.
    type: int
    required: true
  role:
    description: Only include users with this role slug. Comparison is case-insensitive.
    type: str
"""

EXAMPLES = r"""
- name: "Audit project role assignments by user ID"
  ebdruplab.semaphoreui.project_member_audit:
    host: https://semaphore.example.org
    port: 443
    api_token: "{{ semaphore_api_token }}"
    project_id: 7
    role: owner
  register: project_member_audit_result
"""

RETURN = r"""
members:
  description: "Matching members with user_id, roles and mapped_roles. Each list of role slugs uses lowercase."
  type: list
  elements: dict
  returned: success
role_counts:
  description: "Number of included members holding each role across both assignment sources."
  type: dict
  returned: success
"""

from ..module_utils.semaphore_audit import audit_client, project_records


def assignments(api, user):
    direct = user.get("roles")
    if direct is None:
        direct = [user["role"]] if user.get("role") else []
    mapped = user.get("mapped_roles")
    if mapped is None:
        mapped = []
    if not isinstance(direct, list) or not isinstance(mapped, list):
        api.module.fail_json(msg="Invalid project role lists.")
    slugs = [item.get("role") if isinstance(item, dict) else None for item in mapped]
    if any(not isinstance(slug, str) or not slug.strip() for slug in direct + slugs):
        api.module.fail_json(msg="Unexpected project role slug.")
    return {slug.lower() for slug in direct}, {slug.lower() for slug in slugs}


def main():
    api = audit_client(role={"type": "str"})
    role = api.params["role"]
    if role is not None:
        if not role.strip():
            api.module.fail_json(msg="Supply a non-empty role slug.")
        role = role.lower()
    members = []
    counts = {}
    for identifier, item in project_records(api, "user").items():
        direct, mapped = assignments(api, item)
        if role and role not in direct and role not in mapped:
            continue
        members.append({"user_id": identifier, "roles": sorted(direct), "mapped_roles": sorted(mapped)})
        for slug in direct | mapped:
            counts[slug] = counts.get(slug, 0) + 1
    members.sort(key=lambda member: member["user_id"])
    api.module.exit_json(changed=False, members=members, role_counts=dict(sorted(counts.items())))


if __name__ == "__main__":
    main()
