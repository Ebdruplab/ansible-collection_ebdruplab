# SPDX-License-Identifier: MIT
"""Submit a task once, then poll only its assigned ID with a bounded wait."""

import json
import time

from .semaphore_endpoint import Semaphore, request

TASKS = "/project/{project_id}/tasks"
FINISHED = ("success", "error", "stopped")
# Semaphore's IsFinished keeps rejected and confirmed pending until the runner exits.
PENDING = ("waiting", "starting", "running", "stopping", "waiting_confirmation", "confirmed", "rejected")
TASK_STATES = FINISHED + PENDING
REUSABLE = (
    "inventory_id",
    "build_task_id",
    "playbook",
    "environment",
    "arguments",
    "git_branch",
    "commit_hash",
    "params",
    "limit",
)


def task_api(*, submit=False, retry=False):
    identifier = "template_id" if submit and not retry else "task_id"
    options = {
        "project_id": {"type": "int", "required": True},
        identifier: {"type": "int", "required": True},
        "wait_timeout": {"type": "int", "default": 600},
        "poll_interval": {"type": "int", "default": 5},
        "fail_on_error": {"type": "bool", "default": True},
    }
    if submit:
        options["wait"] = {"type": "bool", "default": True}
        options["task"] = {"type": "dict", "no_log": True}
    api = Semaphore(options, sensitive=True)
    for key in ("project_id", identifier, "wait_timeout", "poll_interval"):
        if api.params[key] <= 0:
            api.module.fail_json(msg=f"{key} must be positive.")
    return api


def _positive_id(value):
    return type(value) is int and value > 0


class _TaskRead:
    """Retain the task ID and changed flag if the HTTP client fails mid-poll."""

    def __init__(self, api, task_id, changed):
        self.module = api.module
        self.base_url = api.base_url
        self.params = dict(api.params, task_id=task_id)
        self.result = {"changed": changed, "task_id": task_id}

    def fail_json(self, **error):
        self.module.fail_json(**{**self.result, **error})

    def get(self, *, timeout=None):
        task, status, _ = request(
            self, "GET", TASKS + "/{task_id}", sensitive=True, base_url=self.base_url, timeout=timeout
        )
        self.result["status"] = status
        if (
            not isinstance(task, dict)
            or not _positive_id(task.get("id"))
            or task["id"] != self.params["task_id"]
            or task.get("project_id", self.params["project_id"]) != self.params["project_id"]
            or task.get("status") not in TASK_STATES
        ):
            self.fail_json(msg="Expected the requested task and a recognized Semaphore task status.")
        self.result["task_status"] = task["status"]
        return task


def _finish_task(api, result):
    state = result["task_status"]
    if api.params["fail_on_error"] and state != "success":
        api.module.fail_json(msg=f"Semaphore task {result['task_id']} finished with status {state}.", **result)
    api.module.exit_json(**result)


def wait_for_task(api, task_id, *, changed=False):
    poll = _TaskRead(api, task_id, changed)
    deadline = time.monotonic() + api.params["wait_timeout"]
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            poll.fail_json(
                msg="Timed out waiting for the task. Check its status before starting another run."
            )
        state = poll.get(timeout=min(api.params["timeout"], remaining))["status"]
        if state in FINISHED:
            _finish_task(api, poll.result)
        remaining = deadline - time.monotonic()
        if remaining > 0:
            time.sleep(min(api.params["poll_interval"], remaining))


def _payload(api, source):
    overrides = api.params["task"] or {}
    if set(overrides).difference(REUSABLE, ("secret", "message")):
        api.module.fail_json(msg="Unsupported task override. Supply only documented runtime fields.")
    payload = {key: source[key] for key in REUSABLE if source.get(key) is not None}
    payload.update(overrides)
    for key, value in payload.items():
        if key in ("inventory_id", "build_task_id"):
            valid = _positive_id(value)
        elif key == "params":
            valid = isinstance(value, dict)
        elif key in ("secret", "environment"):
            try:
                if isinstance(value, dict):
                    payload[key] = json.dumps(value)
                    valid = True
                else:
                    valid = isinstance(value, str) and (not value or isinstance(json.loads(value), dict))
            except (TypeError, ValueError):
                valid = False
        else:
            valid = isinstance(value, str)
        if not valid:
            api.module.fail_json(msg=f"Invalid value for task.{key}.")
    return payload


def _submit(api, retry):
    """Keep the original task, request body and POST response out of the wait loop."""
    source = {}
    if retry:
        source = _TaskRead(api, api.params["task_id"], False).get()
        if source["status"] != "error":
            api.module.fail_json(msg="Only a task with status error can be retried.")
        if source.get("workflow_run_id") is not None:
            api.module.fail_json(msg="Retry this task through its parent workflow.")
        template_id = source.get("template_id")
        if not _positive_id(template_id):
            api.module.fail_json(msg="The failed task has no valid template ID.")
    else:
        template_id = api.params["template_id"]
    body = _payload(api, source)
    body["template_id"] = template_id
    if api.module.check_mode:
        api.module.exit_json(changed=True, check_mode=True, skipped_execution=True, template_id=template_id)

    # Never repeat a POST on failure. The server might already have queued the task.
    task, status, _ = api.call("POST", TASKS, body=body)
    if (
        not isinstance(task, dict)
        or not _positive_id(task.get("id"))
        or task["id"] == source.get("id")
        or task.get("project_id", api.params["project_id"]) != api.params["project_id"]
        or task.get("template_id", template_id) != template_id
    ):
        api.module.fail_json(
            msg="Could not verify the new task ID. Check Semaphore before resubmitting.",
            changed=True,
            status=status,
        )
    result = {"changed": True, "task_id": task["id"], "status": status}
    if task.get("status") in TASK_STATES:
        result["task_status"] = task["status"]
    return result


def submit_task(*, retry=False):
    api = task_api(submit=True, retry=retry)
    result = _submit(api, retry)
    if api.params["wait"]:
        # A fast run can already be terminal in the verified submission response.
        if result.get("task_status") in FINISHED:
            _finish_task(api, result)
        wait_for_task(api, result["task_id"], changed=True)
    api.module.exit_json(**result)
