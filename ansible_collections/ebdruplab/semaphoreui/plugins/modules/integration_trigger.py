#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: integration_trigger
short_description: Invoke a webhook using its secret alias
version_added: "5.0.0"
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - "Both GET and POST can start work. Check mode never invokes the webhook."
  - "Changed is true when the server reports at least one task or workflow run in response headers. A successful response may match no rules."
  - "Use C(no_log=true) on tasks handling sensitive data, including registered results."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
options:
  integration_alias:
    description: "Secret path segment at the end of the alias URL."
    type: str
    required: true
  method:
    description: "HTTP method expected by the webhook."
    type: str
    default: "POST"
    choices: ["POST", "GET"]
  payload:
    description: "Optional JSON payload for POST."
    type: dict
  headers:
    description: "Webhook authentication and matching headers. No Semaphore session credentials are added."
    type: dict
"""

EXAMPLES = r"""
- name: Invoke a webhook using its secret alias
  ebdruplab.semaphoreui.integration_trigger:
    host: http://localhost
    port: 3000
    integration_alias: '{{ semaphore_webhook_alias }}'
  register: integration_trigger_result
  no_log: true
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
task_ids:
  description: "Semaphore task ids."
  type: list
  returned: when the API returns this result
workflow_run_ids:
  description: "Semaphore workflow run ids."
  type: list
  returned: when the API returns this result
"""

import json

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            integration_alias=dict(type="str", required=True, no_log=True),
            method=dict(type="str", default="POST", choices=["POST", "GET"]),
            payload=dict(type="dict", no_log=True),
            headers=dict(type="dict", no_log=True),
        ),
        sensitive=True,
        authenticated=False,
    )
    p = api.params
    path = "/integrations/{integration_alias}"
    if p["method"] == "GET" and p["payload"] is not None:
        api.module.fail_json(msg="A webhook payload requires POST.")
    headers = {"Content-Type": "application/json"}
    for key, value in (p["headers"] or {}).items():
        if key.lower() in ("host", "content-length", "transfer-encoding", "connection"):
            api.module.fail_json(msg="Cannot override transport headers.")
        headers[key] = str(value)
    if api.module.check_mode:
        api.module.exit_json(changed=True, check_mode=True, skipped_execution=True)
    # Webhook signatures supplied in headers can cover the exact JSON bytes.
    body = json.dumps(p["payload"]).encode("utf-8") if p["payload"] is not None else None
    _, status, result = api.call(p["method"], path, headers=headers, body=body)
    tasks = result.get_all("X-Semaphore-Task-ID", [])
    runs = result.get_all("X-Semaphore-Workflow-Run-ID", [])
    api.module.exit_json(changed=bool(tasks or runs), status=status, task_ids=tasks, workflow_run_ids=runs)


if __name__ == "__main__":
    main()
