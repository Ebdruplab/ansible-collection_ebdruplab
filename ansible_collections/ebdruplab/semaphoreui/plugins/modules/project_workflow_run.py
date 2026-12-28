#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_workflow_run
short_description: Run and inspect Semaphore workflows
version_added: "5.0.0"
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - "Requires workflows. Start submits a new run each time. Stop skips finished runs. Use C(resolve) for a pending approval."
  - "Use C(no_log=true) on tasks handling sensitive data, including registered results."
  - "Required parameters by operation are listed below."
  - "For C(get), C(stop), C(artifacts), C(approvals) supply O(run_id)."
  - "For C(resolve) supply O(run_id), O(node_id), O(decision)."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: "ID of the project."
    type: int
    required: true
  workflow_id:
    description: "ID of the workflow."
    type: int
    required: true
  operation:
    description: "Operation to perform."
    type: str
    required: true
    choices: ["list", "get", "start", "stop", "artifacts", "approvals", "resolve"]
  run_id:
    description: "ID of the run."
    type: int
  node_id:
    description: "ID of the node."
    type: int
  decision:
    description: "Decision for the approval node."
    type: str
    choices: ["approved", "rejected"]
  environment:
    description: "Workflow survey answers for C(start)."
    type: dict
"""

EXAMPLES = r"""
- name: Run and inspect Semaphore workflows
  ebdruplab.semaphoreui.project_workflow_run:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    workflow_id: 1
    operation: list
  register: project_workflow_run_result
  no_log: true

- name: Run and inspect Semaphore workflows
  ebdruplab.semaphoreui.project_workflow_run:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    workflow_id: 1
    operation: start
    environment:
      release: v1
  register: project_workflow_run_result
  no_log: true
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
runs:
  description: "Semaphore runs."
  type: list
  returned: when the API returns this result
run:
  description: "Semaphore run."
  type: dict
  returned: when the API returns this result
artifacts:
  description: "Semaphore artifacts."
  type: raw
  returned: when the API returns this result
approvals:
  description: "Semaphore approvals."
  type: list
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore
from ..module_utils.semaphore_reports import FINISHED_RUN, fetch_run


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            workflow_id=dict(type="int", required=True),
            operation=dict(
                type="str",
                required=True,
                choices=["list", "get", "start", "stop", "artifacts", "approvals", "resolve"],
            ),
            run_id=dict(type="int"),
            node_id=dict(type="int"),
            decision=dict(type="str", choices=["approved", "rejected"]),
            environment=dict(type="dict", no_log=True),
        ),
        sensitive=True,
        required_if=[
            ["operation", "get", ["run_id"]],
            ["operation", "stop", ["run_id"]],
            ["operation", "artifacts", ["run_id"]],
            ["operation", "approvals", ["run_id"]],
            ["operation", "resolve", ["run_id", "node_id", "decision"]],
        ],
    )
    p = api.params
    op = p["operation"]
    runs = "/project/{project_id}/workflows/{workflow_id}/runs"
    item = runs + "/{run_id}"
    if op == "list":
        api.read(runs, "runs", list)
    elif op == "get":
        api.read(item, "run", dict)
    elif op == "start":
        api.write("POST", runs, body={"environment": p["environment"] or {}}, key="run")
    elif op == "stop":
        run, _, _ = fetch_run(api)
        api.write("POST", item + "/stop", changed=run["status"] not in FINISHED_RUN)
    elif op == "artifacts":
        api.read(item + "/artifacts", "artifacts", (list, dict))
    elif op == "approvals":
        api.read(item + "/approvals", "approvals", list)
    elif op == "resolve":
        api.write("POST", item + "/approvals/{node_id}", body={"status": p["decision"]})


if __name__ == "__main__":
    main()
