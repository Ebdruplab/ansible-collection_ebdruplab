#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r'''
---
module: project_schedule_create
short_description: Create a schedule for a Semaphore project
version_added: "1.0.0"
description:
  - Creates a new recurring or one-time task in a specified Semaphore project using a defined template.
  - Requires authentication via session cookie or API token.
options:
  timeout:
    description: HTTP request timeout in seconds.
    type: int
    default: 30
  state:
    description:
      - Reuse one exact match by schedule name in this project. Multiple matches fail.
      - Set to C(create) for an unconditional POST.
    type: str
    choices: [present, create]
    default: present
    version_added: "5.1.0"
  host:
    description:
      - Hostname or IP address of the Semaphore server (e.g. C(http://localhost)).
    type: str
    required: true
  port:
    description:
      - Port number where the Semaphore API is accessible (e.g. C(3000)).
    type: int
    required: true
  session_cookie:
    description:
      - Session cookie for authenticating the user session.
    type: str
    required: false
    no_log: true
  api_token:
    description:
      - API token for authenticating the user instead of a session cookie.
    type: str
    required: false
    no_log: true
  project_id:
    description:
      - ID of the Semaphore project in which to create the schedule.
    type: int
    required: true
  schedule:
    description:
      - Dictionary containing the schedule details.
    type: dict
    required: true
    suboptions:
      cron_format:
        description:
          - Required for recurring schedules.
        type: str
      type:
        description: Use C(run_at) for a one-time schedule, or C(cron) for a recurring one.
        type: str
      run_at:
        description: Future RFC 3339 timestamp on servers supporting one-time schedules.
        type: str
      delete_after_run:
        description: Delete the schedule after it runs.
        type: bool
      repository_id:
        description: Optional repository for change detection.
        type: int
      task_params:
        description: Task overrides. Use C(no_log=true) when these contain secrets.
        type: dict
      template_id:
        description:
          - ID of the template to be used when the schedule triggers.
        type: int
        required: true
      name:
        description:
          - Human-readable name for the schedule.
        type: str
        required: true
      active:
        description:
          - Whether the schedule is active.
        type: bool
        default: true
  validate_certs:
    description:
      - Whether to validate TLS certificates when using HTTPS.
    type: bool
    default: true
author:
  - "Kristian Ebdrup (@kris9854)"
'''

EXAMPLES = r'''
- name: Create a schedule
  ebdruplab.semaphoreui.project_schedule_create:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    schedule:
      cron_format: "* * * * *"
      template_id: 1
      name: "My Schedule"
      active: true
'''

RETURN = r'''
schedule:
  description:
    - The existing or newly created schedule.
  type: dict
  returned: success
'''

from ..module_utils.semaphore_resources import create_api, create_if_missing
from ..module_utils.semaphore_schedule import schedule_payload


def main():
    api = create_api(schedule=dict(type="dict", required=True))
    payload = schedule_payload(api.module)
    schedule, status = create_if_missing(api, "schedule", payload)
    api.module.exit_json(changed=True, schedule=schedule, status=status)


if __name__ == "__main__":
    main()
