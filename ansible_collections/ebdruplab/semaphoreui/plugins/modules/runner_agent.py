#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: runner_agent
short_description: Register a runner or interact with the Semaphore agent endpoint
version_added: "5.1.0"
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - Use only for an agent you control. For administrative changes use M(ebdruplab.semaphoreui.runner) or M(ebdruplab.semaphoreui.project_runner).
  - Registration exchanges a registration token for a runner token. A shared registration token creates another runner on each request.
  - Polling sends a heartbeat and can consume cache requests. It returns counts only and discards job data and access keys.
  - Do not poll in parallel with a running agent. Reports submit job progress and unregister removes the runner.
  - All operations are explicit actions. Check mode validates without contacting the server. Use HTTPS and C(no_log=true).
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
options:
  operation:
    description: Agent operation to perform.
    type: str
    choices: [register, poll, report, unregister]
    required: true
  registration_token:
    description: One-time or shared registration token. Required only for registration.
    type: str
  registration:
    description: Optional registration fields such as C(name), C(tags), C(enabled), C(max_parallel_tasks), C(project_id) and C(webhook).
    type: dict
  runner_token:
    description: Token of this agent. Required for poll, report and unregister.
    type: str
  jobs:
    description: Agent progress records for C(report). Each requires C(ID) and C(Status). Use the server's runner protocol for other fields.
    type: list
    elements: dict
"""

EXAMPLES = r"""
- name: Register a preconfigured runner once
  ebdruplab.semaphoreui.runner_agent:
    host: https://semaphore.example.org
    port: 443
    operation: register
    registration_token: "{{ one_time_registration_token }}"
  when: runner_token is not defined
  register: registered
  no_log: true
"""

RETURN = r"""
status:
  description: Semaphore HTTP status.
  type: int
  returned: after a request
runner_token:
  description: Credential for the registered agent. Store securely.
  type: str
  returned: on registration
new_jobs:
  description: Number of newly assigned jobs.
  type: int
  returned: on poll
current_jobs:
  description: Number of current jobs.
  type: int
  returned: on poll
clear_cache:
  description: Whether Semaphore requested cache cleanup.
  type: bool
  returned: on poll
terminated_jobs:
  description: IDs of jobs the agent must stop.
  type: list
  elements: int
  returned: on report
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            operation=dict(type="str", required=True, choices=["register", "poll", "report", "unregister"]),
            registration_token=dict(type="str", no_log=True),
            registration=dict(type="dict", no_log=True),
            runner_token=dict(type="str", no_log=True),
            jobs=dict(type="list", elements="dict", no_log=True),
        ),
        authenticated=False,
        sensitive=True,
        mutually_exclusive=[["registration_token", "runner_token"]],
    )
    p = api.params
    op = p["operation"]
    method = {"register": "POST", "poll": "GET", "report": "PUT", "unregister": "DELETE"}[op]
    headers = {"Content-Type": "application/json"}
    body = None
    if op == "register":
        if not (p["registration_token"] or "").strip():
            api.module.fail_json(msg="Supply registration_token to register.")
        body = dict(p["registration"] or {})
        allowed = {"name", "tags", "enabled", "max_parallel_tasks", "project_id", "webhook"}
        if body.keys() - allowed:
            api.module.fail_json(msg="Unsupported registration field.")
        body["registration_token"] = p["registration_token"]
    else:
        if not (p["runner_token"] or "").strip() or p["registration"] is not None:
            api.module.fail_json(msg="Supply only the agent token for this operation.")
        headers["X-Runner-Token"] = p["runner_token"]
    if op == "report":
        if not p["jobs"] or any(
            type(j.get("ID")) is not int
            or j["ID"] <= 0
            or not isinstance(j.get("Status"), str)
            or not j["Status"]
            for j in p["jobs"]
        ):
            api.module.fail_json(msg="Supply job records with a positive ID and a Status.")
        body = {"Jobs": p["jobs"]}
    elif p["jobs"] is not None:
        api.module.fail_json(msg="Supply jobs only for operation=report.")
    if api.module.check_mode:
        api.module.exit_json(changed=True, check_mode=True, skipped_execution=True)
    data, status, _ = api.call(method, "/internal/runners", body=body, headers=headers)
    result = {}
    if op == "register":
        if not isinstance(data, dict) or not isinstance(data.get("token"), str) or not data["token"]:
            api.module.fail_json(
                msg="No agent token returned. Check registration before retrying.", status=status
            )
        result["runner_token"] = data["token"]
    elif op == "poll":
        if not isinstance(data, dict) or "new_jobs" not in data:
            api.module.fail_json(msg="Unexpected runner state.", status=status)
        for field, key in (("CurrentJobs", "current_jobs"), ("new_jobs", "new_jobs")):
            jobs = data.get(field)
            if jobs is not None and not isinstance(jobs, list):
                api.module.fail_json(msg="Unexpected job list.", status=status)
            result[key] = len(jobs or [])
        result["clear_cache"] = data.get("clear_cache") is True
    elif op == "report":
        if status == 204:
            data = {}
        ids = data.get("terminated_jobs", []) if isinstance(data, dict) else None
        if not isinstance(ids, list) or not all(type(job) is int for job in ids):
            api.module.fail_json(msg="Unexpected runner progress response.", status=status)
        result["terminated_jobs"] = ids
    api.module.exit_json(changed=True, status=status, **result)


if __name__ == "__main__":
    main()
