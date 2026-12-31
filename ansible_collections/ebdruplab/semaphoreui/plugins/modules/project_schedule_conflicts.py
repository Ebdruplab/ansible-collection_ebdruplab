#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_schedule_conflicts
short_description: Identify active schedules sharing a template and trigger
version_added: "5.1.0"
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - "Finds active schedules targeting the same template with the same cron expression or one-time timestamp. Cron spacing is normalized."
  - "Checks matching trigger text only. Equivalent expressions or timestamps in different time zones may be missed. Repository conditions and run parameters may make simultaneous schedules intentional."
  - "The result includes IDs and trigger types only. It excludes branch names, task parameters and credentials."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: ID of the project to inspect.
    type: int
    required: true
  template_id:
    description: Restrict the report to this template.
    type: int
"""

EXAMPLES = r"""
- name: "Identify active schedules sharing a template and trigger"
  ebdruplab.semaphoreui.project_schedule_conflicts:
    host: https://semaphore.example.org
    port: 443
    api_token: "{{ semaphore_api_token }}"
    project_id: 7
    template_id: 42
  register: project_schedule_conflicts_result
"""

RETURN = r"""
has_conflicts:
  description: "True when multiple active schedules share a trigger for one template."
  type: bool
  returned: success
conflicts:
  description: "Each entry contains template_id, trigger_type (cron or run_at), and sorted schedule_ids."
  type: list
  elements: dict
  returned: success
"""

from ..module_utils.semaphore_audit import audit_client, duplicate_groups, project_records


def active_triggers(api, selected):
    for identifier, item in project_records(api, "schedule").items():
        if not isinstance(item.get("active"), bool):
            api.module.fail_json(msg="Expected a boolean schedule active flag.")
        if not item["active"]:
            continue
        target = item.get("template_id")
        if type(target) is not int or target <= 0:
            api.module.fail_json(msg="Expected a positive schedule template ID.")
        if selected is not None and target != selected:
            continue
        kind = item.get("type") or "cron"
        if kind not in ("cron", "run_at"):
            api.module.fail_json(msg="Unsupported active schedule type.")
        trigger = item.get("cron_format" if kind == "cron" else "run_at")
        if not isinstance(trigger, str) or not trigger.strip():
            api.module.fail_json(msg="Missing trigger for an active schedule.")
        yield (target, kind, " ".join(trigger.split())), identifier


def main():
    api = audit_client(template_id={"type": "int"})
    selected = api.params["template_id"]
    if selected is not None and selected <= 0:
        api.module.fail_json(msg="Supply a positive template ID.")
    conflicts = [
        {"template_id": target, "trigger_type": kind, "schedule_ids": sorted(ids)}
        for (target, kind, _), ids in duplicate_groups(active_triggers(api, selected))
    ]
    api.module.exit_json(changed=False, has_conflicts=bool(conflicts), conflicts=conflicts)


if __name__ == "__main__":
    main()
