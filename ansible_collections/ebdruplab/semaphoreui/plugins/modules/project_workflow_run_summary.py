#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_workflow_run_summary
short_description: Inspect a workflow run and locate blocked or failed nodes
version_added: "5.1.0"
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - "Requires Semaphore workflow support."
  - "Reports only IDs, status values and counts for the graph pinned to this run. Survey answers, approval messages, artifacts and task parameters are excluded."
  - "Nodes with no task, approval or delay record are counted as unrecorded, including notes."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: ID of the project.
    type: int
    required: true
  workflow_id:
    description: ID of the workflow.
    type: int
    required: true
  run_id:
    description: ID of the workflow run.
    type: int
    required: true
"""

EXAMPLES = r"""
- name: "Inspect a workflow run and locate blocked or failed nodes"
  ebdruplab.semaphoreui.project_workflow_run_summary:
    host: https://semaphore.example.org
    port: 443
    api_token: "{{ semaphore_api_token }}"
    project_id: 7
    workflow_id: 3
    run_id: 9
  register: report
"""

RETURN = r"""
status:
  description: HTTP status of the last successful request.
  type: int
  returned: success
state:
  description: Workflow run status.
  type: str
  returned: success
finished:
  description: Whether the run has finished.
  type: bool
  returned: success
nodes:
  description: Node IDs with recorded kind, state and task ID when present.
  type: list
  elements: dict
  returned: success
pending_approval_node_ids:
  description: Node IDs awaiting an approval decision.
  type: list
  elements: int
  returned: success
failed_task_ids:
  description: IDs of tasks with error status.
  type: list
  elements: int
  returned: success
unrecorded:
  description: Number of graph nodes without execution records.
  type: int
  returned: success
"""

from ..module_utils.semaphore_reports import (
    FINISHED_RUN,
    REQUIRED_ID,
    TASK_STATES,
    fetch_run,
    valid_id,
    workflow_api,
)

STATES = {
    "task": TASK_STATES,
    "approval": {"pending", "approved", "rejected"},
    "delay": {"waiting", "success", "stopped"},
}


def main():
    api = workflow_api(run_id=REQUIRED_ID)
    run, nodes, status = fetch_run(api)
    if nodes is None:
        nodes = []
    if not isinstance(nodes, list):
        api.module.fail_json(msg="Expected workflow run nodes as a list.")
    recorded = []
    failed = []
    pending = []
    seen = set()
    for entry in nodes:
        if not isinstance(entry, dict) or not isinstance(entry.get("node"), dict):
            api.module.fail_json(msg="Invalid workflow node record.")
        node_id = entry["node"].get("id")
        if not valid_id(node_id) or node_id in seen:
            api.module.fail_json(msg="Invalid or duplicate workflow node ID.")
        seen.add(node_id)
        kinds = [key for key in STATES if entry.get(key) is not None]
        if not kinds:
            continue
        if len(kinds) > 1:
            api.module.fail_json(msg="Conflicting workflow node execution records.")
        kind = kinds[0]
        record = entry[kind]
        state = record.get("status") if isinstance(record, dict) else None
        if not isinstance(state, str) or state not in STATES[kind]:
            api.module.fail_json(msg="Invalid node execution status.")
        row = {"node_id": node_id, "kind": kind, "state": state}
        if kind == "task":
            if not valid_id(record.get("id")):
                api.module.fail_json(msg="Missing task ID for workflow node.")
            row["task_id"] = record["id"]
            if state == "error":
                failed.append(record["id"])
        elif kind == "approval" and state == "pending":
            pending.append(node_id)
        recorded.append(row)
    api.module.exit_json(
        changed=False,
        status=status,
        state=run["status"],
        finished=run["status"] in FINISHED_RUN,
        nodes=recorded,
        failed_task_ids=failed,
        pending_approval_node_ids=pending,
        unrecorded=len(nodes) - len(recorded),
    )


if __name__ == "__main__":
    main()
