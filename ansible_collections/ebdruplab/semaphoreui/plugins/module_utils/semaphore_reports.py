# SPDX-License-Identifier: MIT
"""Read-only, allow-listed facts about Semaphore tasks and workflow runs."""

from collections import Counter
from datetime import datetime
from statistics import mean, median

from .semaphore_endpoint import Semaphore
from .semaphore_tasks import FINISHED as FINISHED_TASK
from .semaphore_tasks import PENDING

WORKFLOW = "/project/{project_id}/workflows/{workflow_id}"
RUNS = WORKFLOW + "/runs"
FINISHED_RUN = {"success", "failed", "stopped"}
RUN_STATES = FINISHED_RUN | {"running", "approval"}
TASK_STATES = FINISHED_TASK + PENDING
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


def validate_record(api, record, *, workflow=False):
    """Reject mismatched identifiers and avoid echoing unexpected data."""
    expected = {"project_id": api.params["project_id"]}
    if workflow:
        expected["workflow_template_id"] = api.params["workflow_id"]
        if "run_id" in api.params:
            expected["id"] = api.params["run_id"]
    elif api.params.get("template_id"):
        expected["template_id"] = api.params["template_id"]
    if not isinstance(record, dict) or not valid_id(record.get("id")):
        api.module.fail_json(msg="Missing or invalid execution ID in Semaphore response.")
    for key, value in expected.items():
        if key in record and (not valid_id(record[key]) or record[key] != value):
            api.module.fail_json(msg=f"Unexpected {key} in Semaphore response.")
    state = record.get("status")
    if not isinstance(state, str) or state not in (RUN_STATES if workflow else TASK_STATES):
        api.module.fail_json(msg="Unknown execution status in Semaphore response.")


def fetch_run(api):
    details, status, _ = api.fetch(RUNS + "/{run_id}", dict)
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
    tasks = tasks[:count]
    for task in tasks:
        validate_record(api, task)
    return api, tasks, status


def timestamp(value):
    if not isinstance(value, str):
        return None
    try:
        # Python 3.10 needs a numeric UTC offset and exactly six subsecond digits.
        if value.endswith("Z"):
            value = value[:-1] + "+00:00"
        if "." in value:
            seconds, fraction = value.split(".", 1)
            offset_index = next((i for i, char in enumerate(fraction) if char in "+-"), len(fraction))
            digits, offset = fraction[:offset_index], fraction[offset_index:]
            if not digits.isdigit():
                return None
            value = seconds + "." + digits[:6].ljust(6, "0") + offset
        instant = datetime.fromisoformat(value)
        return instant if instant.tzinfo else None
    except ValueError:
        return None


def summarize(records, terminal):
    counts = Counter(item["status"] for item in records)
    completed = sum(counts[status] for status in terminal)
    durations = []
    for item in records:
        if item["status"] not in terminal:
            continue
        start, end = timestamp(item.get("start")), timestamp(item.get("end"))
        if start and end and end >= start:
            durations.append((end - start).total_seconds())
    facts = {
        "total": len(records),
        "status_counts": dict(counts),
        "finished": completed,
        "unfinished": len(records) - completed,
        "timed": len(durations),
    }
    if completed:
        facts["success_percent"] = round(100 * counts["success"] / completed, 2)
    if durations:
        facts["mean_seconds"] = round(mean(durations), 3)
        facts["median_seconds"] = round(median(durations), 3)
        facts["max_seconds"] = round(max(durations), 3)
    return facts
