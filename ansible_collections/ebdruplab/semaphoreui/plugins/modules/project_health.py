#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_health
short_description: Check project dependency IDs against visible resources
version_added: "5.1.0"
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - "Compares IDs in templates, inventories, repositories, schedules and integrations with eight project lists. Checks project resources only, including legacy and multiple variable groups."
  - "Use an account with project-wide visibility. Permission filtering or concurrent edits can leave a reference unresolved even when its target exists."
  - "Ignores unset optional IDs. Does not connect to external systems, validate credentials or inspect workflow targets."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: ID of the project to inspect.
    type: int
    required: true
"""

EXAMPLES = r"""
- name: "Check project dependency IDs against visible resources"
  ebdruplab.semaphoreui.project_health:
    host: https://semaphore.example.org
    port: 443
    api_token: "{{ semaphore_api_token }}"
    project_id: 7
  register: project_health_result
"""

RETURN = r"""
healthy:
  description: "True when every checked dependency ID is visible."
  type: bool
  returned: success
unresolved:
  description: "Each finding includes resource, resource_id, field, target and target_id."
  type: list
  elements: dict
  returned: success
counts:
  description: "Number of visible resources for each kind."
  type: dict
  returned: success
"""

from ..module_utils.semaphore_audit import NAMED, audit_client, project_records

LINKS = {
    "template": {
        "inventory_id": "inventory",
        "repository_id": "repository",
        "view_id": "view",
        "build_template_id": "template",
    },
    "inventory": {
        "repository_id": "repository",
        "template_id": "template",
        "ssh_key_id": "key",
        "become_key_id": "key",
    },
    "repository": {"ssh_key_id": "key"},
    "schedule": {"template_id": "template", "repository_id": "repository"},
    "integration": {"template_id": "template", "auth_secret_id": "key"},
}


def dependencies(api, kind, item):
    for field, target in LINKS[kind].items():
        yield field, target, item.get(field)
    if kind == "template":
        # A modern list supersedes the deprecated single ID, including an explicit empty list.
        environments = item.get("environment_ids")
        if environments is None:
            yield "environment_id", "environment", item.get("environment_id")
        elif isinstance(environments, list):
            for identifier in environments:
                yield "environment_ids", "environment", identifier
        else:
            api.module.fail_json(msg="Unexpected environment_ids in a template.")


def main():
    api = audit_client()
    # Discard unrelated data (inventory contents, repository details, etc.) after each read.
    fields = {**LINKS, "template": (*LINKS["template"], "environment_id", "environment_ids")}
    records = {
        kind: project_records(api, kind, fields=fields.get(kind, ()))
        for kind in (*NAMED, "integration", "schedule")
    }
    counts = {kind: len(items) for kind, items in records.items()}
    unresolved = []
    for kind in LINKS:
        findings = []
        for identifier, item in records[kind].items():
            for field, target, ref in dependencies(api, kind, item):
                if ref is None:
                    continue
                if type(ref) is not int or ref < 0:
                    api.module.fail_json(msg=f"Unexpected {field} in the {kind} list.")
                if ref and ref not in records[target]:
                    findings.append(
                        {
                            "resource": kind,
                            "resource_id": identifier,
                            "field": field,
                            "target": target,
                            "target_id": ref,
                        }
                    )
        findings.sort(key=lambda finding: finding["resource_id"])
        unresolved.extend(findings)
    api.module.exit_json(changed=False, healthy=not unresolved, counts=counts, unresolved=unresolved)


if __name__ == "__main__":
    main()
