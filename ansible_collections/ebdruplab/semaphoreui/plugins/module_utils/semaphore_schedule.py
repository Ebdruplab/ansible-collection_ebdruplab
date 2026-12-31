# SPDX-License-Identifier: MIT

from ansible.module_utils.parsing.convert_bool import boolean


def schedule_payload(module, current=None):
    """Preserve the writable schedule fields omitted from a partial update."""
    fields = (
        "name",
        "template_id",
        "cron_format",
        "active",
        "type",
        "run_at",
        "repository_id",
        "delete_after_run",
        "task_params",
    )
    existing = current or {}
    desired = module.params["schedule"]
    data = {}
    for field in fields:
        if field in desired:
            data[field] = desired[field]
        elif field in existing:
            data[field] = existing[field]
    if desired.get("task_params"):
        task_params = existing.get("task_params") or {}
        if not isinstance(task_params, dict) or not isinstance(desired["task_params"], dict):
            module.fail_json(msg="Schedule task_params must be a dictionary.")
        if task_params:
            data["task_params"] = {**task_params, **desired["task_params"]}
    if current is not None:
        data.update(project_id=module.params["project_id"], id=module.params["schedule_id"])

    if not data.get("name") or data.get("template_id") is None:
        module.fail_json(msg="A schedule requires name and template_id.")
    try:
        for key in ("template_id", "repository_id"):
            if data.get(key) is not None:
                data[key] = int(data[key])
        data.setdefault("active", True)
        for key in ("active", "delete_after_run"):
            if key in data:
                data[key] = boolean(data[key], strict=True)
    except (TypeError, ValueError):
        module.fail_json(msg="Invalid schedule ID or boolean option.")

    if desired.get("run_at") and "type" not in desired:
        data["type"] = "run_at"
    if data.get("type") == "run_at":
        if not data.get("run_at"):
            module.fail_json(msg="A one-time schedule requires run_at.")
        data["cron_format"] = ""
    else:
        if data.get("type") not in ("", "cron", None):
            module.fail_json(msg="Schedule type must be cron or run_at.")
        if not data.get("cron_format"):
            module.fail_json(msg="A cron schedule requires cron_format.")
        data["type"] = ""
        data.pop("run_at", None)
    return data
