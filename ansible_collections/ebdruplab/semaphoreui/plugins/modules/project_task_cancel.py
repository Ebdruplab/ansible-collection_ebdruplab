#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License

DOCUMENTATION = r'''
---
module: project_task_cancel
short_description: Cancel a running Semaphore task
version_added: "1.0.0"
description:
  - Skip finished tasks and tasks already stopping. Set C(force=true) to escalate a pending stop.
  - Sends a cancellation request for a specific running task in a Semaphore project.
options:
  timeout:
    description: HTTP request timeout in seconds.
    type: int
    default: 30
  host:
    description:
      - Hostname or IP of the Semaphore server (e.g. http://localhost).
    type: str
    required: true
  port:
    description:
      - Port where Semaphore API is listening (e.g. 3000).
    type: int
    required: true
  project_id:
    description:
      - ID of the project containing the task.
    type: int
    required: true
  task_id:
    description:
      - ID of the task to cancel.
    type: int
    required: true
  force:
    description: Force the task to stop.
    type: bool
    default: false
    version_added: "5.0.0"
  session_cookie:
    description:
      - Session cookie for authentication (optional if api_token is used).
    type: str
    required: false
    no_log: true
  api_token:
    description:
      - API token for authentication (optional if session_cookie is used).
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
- name: Cancel a running task
  ebdruplab.semaphoreui.project_task_cancel:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    task_id: 42
'''

RETURN = r'''
cancelled:
  description:
    - Whether the task was successfully cancelled.
  type: bool
  returned: always
status:
  description:
    - HTTP status code returned by the Semaphore API.
  type: int
  returned: always
'''

from ..module_utils.semaphore_endpoint import Semaphore
from ..module_utils.semaphore_tasks import FINISHED, PENDING, TASKS


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            task_id=dict(type="int", required=True),
            force=dict(type="bool", default=False),
        ),
        sensitive=True,
    )
    path = TASKS + "/{task_id}"
    task, status, _ = api.fetch(path, dict)
    state = task.get("status")
    if (
        task.get("id") != api.params["task_id"]
        or state not in FINISHED + PENDING
        or task.get("project_id", api.params["project_id"]) != api.params["project_id"]
    ):
        api.module.fail_json(msg="Unexpected task or status in the cancellation response.")
    force = api.params["force"]
    if state in FINISHED or (state == "stopping" and not force):
        api.module.exit_json(changed=False, cancelled=False, status=status)
    if api.module.check_mode:
        api.module.exit_json(
            changed=True, cancelled=False, status=status, check_mode=True, skipped_execution=True
        )
    _, status, _ = api.call("POST", path + "/stop", body={"force": force})
    api.module.exit_json(changed=True, cancelled=True, status=status)


if __name__ == "__main__":
    main()
