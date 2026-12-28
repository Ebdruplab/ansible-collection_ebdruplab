#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License

DOCUMENTATION = r'''
---
module: project_schedule_update
short_description: Update a schedule in a Semaphore project
version_added: "1.0.0"
description:
  - Updates a schedule for a given project in Semaphore by ID.
  - Non-empty C(task_params) dictionaries are merged with existing overrides. An empty dictionary clears them.
options:
  timeout:
    description: HTTP request timeout in seconds.
    type: int
    default: 30
  host:
    description:
      - Hostname or IP address of the Semaphore server (including protocol).
    type: str
    required: true
  port:
    description:
      - Port where the Semaphore API is available (e.g. 3000).
    type: int
    required: true
  project_id:
    description:
      - ID of the project that owns the schedule.
    type: int
    required: true
  schedule_id:
    description:
      - ID of the schedule to update.
    type: int
    required: true
  schedule:
    description:
      - Dictionary of changes. Omitted schedule fields are preserved.
      - Supports C(name), C(template_id), C(active), C(type), C(cron_format), C(run_at), C(delete_after_run), C(repository_id) and C(task_params).
      - Use C(type=cron) and supply C(cron_format) to convert a one-time schedule to a recurring schedule.
    type: dict
    required: true
  session_cookie:
    description:
      - Session cookie for authentication.
    type: str
    required: false
    no_log: true
  api_token:
    description:
      - API token for authentication.
    type: str
    required: false
    no_log: true
  validate_certs:
    description:
      - Whether to validate TLS certificates.
    type: bool
    default: true
author:
  - "Kristian Ebdrup (@kris9854)"
'''

EXAMPLES = r'''
- name: Update a schedule
  ebdruplab.semaphoreui.project_schedule_update:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    schedule_id: 5
    schedule:
      name: "Updated Schedule"
      cron_format: "0 * * * *"
      template_id: 1
      active: true
'''

RETURN = r'''
updated:
  description:
    - Whether the schedule was successfully updated.
  type: bool
  returned: always
schedule:
  description:
    - The updated schedule object returned from the API.
  type: dict
  returned: success
status:
  description:
    - HTTP status code from the Semaphore API.
  type: int
  returned: always
'''

from ..module_utils.semaphore_endpoint import Semaphore
from ..module_utils.semaphore_schedule import schedule_payload


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            schedule_id=dict(type="int", required=True),
            schedule=dict(type="dict", required=True),
        ),
        sensitive=True,
    )
    path = "/project/{project_id}/schedules/{schedule_id}"
    current, status, _ = api.fetch(path, dict)
    payload = schedule_payload(api.module, current)
    if any(current.get(key, payload[key]) != payload[key] for key in ("id", "project_id")):
        api.module.fail_json(msg="Schedule identity does not match the request.")
    defaults = {"active": True, "delete_after_run": False, "type": "", "cron_format": ""}
    changed = any(
        current.get(k, defaults.get(k)) != v for k, v in payload.items() if k not in ("id", "project_id")
    )
    if not changed:
        api.module.exit_json(changed=False, updated=False, schedule=current, status=status)
    if api.module.check_mode:
        api.module.exit_json(
            changed=True,
            updated=False,
            check_mode=True,
            skipped_execution=True,
            planned={"project_id": payload["project_id"], "name": payload["name"]},
        )
    data, status, _ = api.call("PUT", path, body=payload)
    if not isinstance(data, dict):
        data, _, _ = api.fetch(path, dict)
    api.module.exit_json(changed=True, updated=True, schedule=data, status=status)


if __name__ == "__main__":
    main()
