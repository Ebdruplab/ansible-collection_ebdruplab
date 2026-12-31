#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_workflow_run_wait
short_description: Wait for a Semaphore workflow run to finish
version_added: "5.1.0"
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - "Requires Semaphore workflow support."
  - "Polls until success, failure, stop or the configured wait limit. The approval state is nonterminal. Check mode reads once and returns the current state without waiting."
  - "Each read uses the smaller of the HTTP timeout and the remaining wait time. An in-flight request may finish later. Timeout leaves the remote run untouched."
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
  wait_timeout:
    description: Maximum polling time in seconds, from 1 to 86400.
    type: int
    default: 300
  poll_interval:
    description: Seconds between reads, from 1 to 300.
    type: int
    default: 5
  return_on_approval:
    description: Return early with C(finished=false) when approval is required.
    type: bool
    default: false
  fail_on_error:
    description: Fail on a failed or stopped workflow, including in check mode.
    type: bool
    default: true
"""

EXAMPLES = r"""
- name: "Wait for a Semaphore workflow run to finish"
  ebdruplab.semaphoreui.project_workflow_run_wait:
    host: https://semaphore.example.org
    port: 443
    api_token: "{{ semaphore_api_token }}"
    project_id: 7
    workflow_id: 3
    run_id: 9
    wait_timeout: 600
    poll_interval: 5
    return_on_approval: true
    fail_on_error: true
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
  description: Whether the run reached a terminal state.
  type: bool
  returned: success
attempts:
  description: Number of reads performed.
  type: int
  returned: success
run_id:
  description: ID of the monitored run.
  type: int
  returned: success
"""

import time

from ..module_utils.semaphore_reports import (
    FINISHED_RUN,
    REQUIRED_ID,
    fetch_run,
    workflow_api,
)


def _poll_run(api, timeout):
    """Release the full run and its nodes before sleeping or issuing the next read."""
    run, _, status = fetch_run(api, timeout=timeout)
    return run["id"], run["status"], status


def main():
    api = workflow_api(
        run_id=REQUIRED_ID,
        wait_timeout={"type": "int", "default": 300},
        poll_interval={"type": "int", "default": 5},
        return_on_approval={"type": "bool", "default": False},
        fail_on_error={"type": "bool", "default": True},
    )
    params = api.params
    if not 1 <= params["wait_timeout"] <= 86400 or not 1 <= params["poll_interval"] <= 300:
        api.module.fail_json(msg="Use wait_timeout from 1 to 86400 and poll_interval from 1 to 300.")
    remaining = params["wait_timeout"]
    deadline = time.monotonic() + remaining
    attempts = 0
    while True:
        run_id, state, status = _poll_run(api, min(params["timeout"], remaining))
        attempts += 1
        result = {
            "changed": False,
            "state": state,
            "status": status,
            "run_id": run_id,
            "finished": state in FINISHED_RUN,
            "attempts": attempts,
        }
        if params["fail_on_error"] and state in ("failed", "stopped"):
            api.module.fail_json(msg=f"Workflow run {state}.", **result)
        if (
            result["finished"]
            or api.module.check_mode
            or (params["return_on_approval"] and state == "approval")
        ):
            api.module.exit_json(**result)
        remaining = deadline - time.monotonic()
        if remaining > 0:
            time.sleep(min(remaining, params["poll_interval"]))
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            api.module.fail_json(msg="Timed out waiting for the workflow run.", **result)


if __name__ == "__main__":
    main()
