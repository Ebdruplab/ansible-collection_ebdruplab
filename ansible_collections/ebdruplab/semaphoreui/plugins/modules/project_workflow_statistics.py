#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_workflow_statistics
short_description: Summarize workflow run outcomes and durations
version_added: "5.1.0"
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - "Requires Semaphore workflow support."
  - "Uses the runs returned by the workflow runs endpoint. Optionally select one workflow revision. Survey answers, task parameters and artifacts are never returned."
  - "Includes total, status_counts, finished, unfinished and timed counts. Success percentage covers finished executions including stopped ones. The mean, median and maximum durations in seconds use only finished records with valid start and end times. Undefined metrics are omitted."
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
  revision_id:
    description: Only include runs pinned to this revision ID.
    type: int
"""

EXAMPLES = r"""
- name: "Summarize workflow run outcomes and durations"
  ebdruplab.semaphoreui.project_workflow_statistics:
    host: https://semaphore.example.org
    port: 443
    api_token: "{{ semaphore_api_token }}"
    project_id: 7
    workflow_id: 3
    revision_id: 15
  register: report
"""

RETURN = r"""
status:
  description: HTTP status of the last successful request.
  type: int
  returned: success
summary:
  description: Workflow run metrics for the requested selection.
  type: dict
  returned: success
approval_run_ids:
  description: IDs of runs awaiting approval.
  type: list
  elements: int
  returned: success
failed_run_ids:
  description: IDs of failed runs.
  type: list
  elements: int
  returned: success
"""

from ..module_utils.semaphore_reports import (
    FINISHED_RUN,
    RUNS,
    ExecutionSummary,
    valid_id,
    validate_record,
    workflow_api,
)


def main():
    api = workflow_api(revision_id={"type": "int"})
    revision = api.params["revision_id"]
    if revision is not None and not valid_id(revision):
        api.module.fail_json(msg="revision_id must be positive.")
    runs, status, _ = api.fetch(RUNS, list)
    summary = ExecutionSummary(FINISHED_RUN)
    approvals = []
    failures = []
    for run in runs:
        validate_record(api, run, workflow=True)
        if revision is not None and (not valid_id(run.get("revision_id")) or run["revision_id"] != revision):
            continue
        summary.add(run)
        if run["status"] == "approval":
            approvals.append(run["id"])
        elif run["status"] == "failed":
            failures.append(run["id"])
    api.module.exit_json(
        changed=False,
        status=status,
        summary=summary.facts(),
        approval_run_ids=approvals,
        failed_run_ids=failures,
    )


if __name__ == "__main__":
    main()
