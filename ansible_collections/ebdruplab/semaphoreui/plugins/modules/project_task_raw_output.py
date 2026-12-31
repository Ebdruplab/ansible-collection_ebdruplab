#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License

DOCUMENTATION = r'''
---
module: project_task_raw_output
short_description: Get raw output of a task in Semaphore
version_added: "1.0.0"
description:
  - Retrieves the raw output from a specific task in a Semaphore project.
options:
  host:
    type: str
    required: true
    description: Hostname of the Semaphore server, including protocol (e.g., http://localhost).
  port:
    type: int
    required: true
    description: Port of the Semaphore server (e.g., 3000).
  project_id:
    type: int
    required: true
    description: ID of the project containing the task.
  task_id:
    type: int
    required: true
    description: ID of the task to get the raw output from.
  session_cookie:
    type: str
    required: false
    no_log: true
    description: Session cookie from a previous login.
  api_token:
    type: str
    required: false
    no_log: true
    description: API token to authenticate instead of session cookie.
  validate_certs:
    type: bool
    default: true
    description: Whether to validate TLS certificates.
author:
  - "Kristian Ebdrup (@kris9854)"
'''

EXAMPLES = r'''
- name: Get raw output from task 8
  ebdruplab.semaphoreui.project_task_raw_output:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    task_id: 8
'''

RETURN = r'''
raw_output:
  description: The raw output of the specified task.
  type: str
  returned: success
  sample: |
    PLAY [localhost] ***********************************************************

    TASK [Gathering Facts] *****************************************************
    ok: [localhost]

    TASK [Print Hello World] ***************************************************
    ok: [localhost] => {
        "msg": "Hello World"
    }

    PLAY RECAP *****************************************************************
    localhost                  : ok=2    changed=0    unreachable=0    failed=0   
'''

from ..module_utils.semaphore_read import get_text, read_module


def main():
    module = read_module(
        project_id=dict(type="int", required=True),
        task_id=dict(type="int", required=True),
    )
    raw_output = get_text(module, "/project/{project_id}/tasks/{task_id}/raw_output", accept="text/plain")
    module.exit_json(changed=False, raw_output=raw_output)


if __name__ == "__main__":
    main()
