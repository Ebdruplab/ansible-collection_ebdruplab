# SPDX-License-Identifier: MIT
"""Read-only, allow-listed facts about Semaphore tasks and workflow runs."""

from datetime import datetime

from .semaphore_endpoint import Semaphore
from .semaphore_tasks import FINISHED, TASK_STATES

WORKFLOW = "/project/{project_id}/workflows/{workflow_id}"
RUNS = WORKFLOW + "/runs"
FINISHED_TASK = FINISHED
FINISHED_RUN = {"success", "failed", "stopped"}
RUN_STATES = FINISHED_RUN | {"running", "approval"}
REQUIRED_ID = {"type": "int", "required": True}


def valid_id(value):
    return type(value) is int and value > 0


def report_api(**options):
    api = Semaphore({"project_id": REQUIRED_ID, **options}, sensitive=True)
    for key in ("project_id", "template_id", "workflow_id", "run_id"):
        if api.params.get(key) is not None and not valid_id(api.params[key]):
            api.module.fail_json(msg=f"{key} must be a positive ID.")
    return api


def workflow_api(**options):
    return report_api(workflow_id=REQUIRED_ID, **options)


def _check_id(api, record, key, expected):
    if key in record and (not valid_id(record[key]) or record[key] != expected):
        api.module.fail_json(msg=f"Unexpected {key} in Semaphore response.")


def validate_record(api, record, *, workflow=False):
    """Reject mismatched identifiers and avoid echoing unexpected data."""
    if not isinstance(record, dict) or not valid_id(record.get("id")):
        api.module.fail_json(msg="Missing or invalid execution ID in Semaphore response.")
    _check_id(api, record, "project_id", api.params["project_id"])
    if workflow:
        _check_id(api, record, "workflow_template_id", api.params["workflow_id"])
        if "run_id" in api.params:
            _check_id(api, record, "id", api.params["run_id"])
    elif api.params.get("template_id"):
        _check_id(api, record, "template_id", api.params["template_id"])
    state = record.get("status")
    if not isinstance(state, str) or state not in (RUN_STATES if workflow else TASK_STATES):
        api.module.fail_json(msg="Unknown execution status in Semaphore response.")


def fetch_run(api, *, timeout=None):
    details, status, _ = api.fetch(RUNS + "/{run_id}", dict, timeout=timeout)
    run = details.get("run")
    validate_record(api, run, workflow=True)
    return run, details.get("nodes"), status


def task_page(*, by_template=False, **options):
    if not by_template:
        options["template_id"] = {"type": "int"}
    api = report_api(count={"type": "int", "default": 100}, **options)
    count = api.params["count"]
    if not 1 <= count <= 200:
        api.module.fail_json(msg="count must be between 1 and 200.")
    if "age_seconds" in options and api.params["age_seconds"] <= 0:
        api.module.fail_json(msg="age_seconds must be positive.")
    path = "/project/{project_id}/tasks/last"
    if api.params.get("template_id"):
        path = "/project/{project_id}/templates/{template_id}/tasks/last"
    tasks, status, _ = api.fetch(path, list, query={"count": count})
    # Older servers may ignore the requested limit.
    if len(tasks) > count:
        tasks = tasks[:count]
    for task in tasks:
        validate_record(api, task)
    return api, tasks, status


def timestamp(value):
    if not isinstance(value, str):
        return None
    try:
        # Python 3.10 needs a numeric UTC offset and exactly six subsecond digits.
        if "." in value:
            seconds, fraction = value.split(".", 1)
            if fraction.endswith("Z"):
                digits, offset = fraction[:-1], "+00:00"
            else:
                index = max(fraction.find("+"), fraction.find("-"))
                if index == -1:
                    return None
                digits, offset = fraction[:index], fraction[index:]
            if not digits.isdigit():
                return None
            value = seconds + "." + digits[:6].ljust(6, "0") + offset
        elif value.endswith("Z"):
            value = value[:-1] + "+00:00"
        instant = datetime.fromisoformat(value)
        return instant if instant.tzinfo else None
    except ValueError:
        return None


class ExecutionSummary:
    """Collect outcomes as records arrive. Only exact duration metrics need samples."""

    def __init__(self, terminal=FINISHED_TASK):
        self.terminal = terminal
        self.counts = {}
        self.completed = 0
        self.durations = []

    def add(self, item):
        state = item["status"]
        self.counts[state] = self.counts.get(state, 0) + 1
        if state not in self.terminal:
            return
        self.completed += 1
        start = timestamp(item.get("start"))
        if start is None:
            return
        end = timestamp(item.get("end"))
        if end and end >= start:
            self.durations.append((end - start).total_seconds())

    def facts(self):
        total = sum(self.counts.values())
        timed = len(self.durations)
        facts = {
            "total": total,
            "status_counts": self.counts,
            "finished": self.completed,
            "unfinished": total - self.completed,
            "timed": timed,
        }
        if self.completed:
            facts["success_percent"] = round(100 * self.counts.get("success", 0) / self.completed, 2)
        if timed:
            # Sort the private sample in place for the exact median and maximum.
            self.durations.sort()
            middle = timed // 2
            median = self.durations[middle]
            if timed % 2 == 0:
                median = (self.durations[middle - 1] + median) / 2
            if timed == 1:
                average = median
            else:
                from statistics import mean

                average = mean(self.durations)
            facts["mean_seconds"] = round(average, 3)
            facts["median_seconds"] = round(median, 3)
            facts["max_seconds"] = round(self.durations[-1], 3)
        return facts
