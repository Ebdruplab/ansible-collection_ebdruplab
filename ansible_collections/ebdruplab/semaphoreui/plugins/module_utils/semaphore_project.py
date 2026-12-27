# SPDX-License-Identifier: MIT


def plan_project_update(current, desired, project_id):
    """Compare managed fields and preserve omitted settings for a full PUT."""
    # GET omits zero values. POST accepts demo and type, but PUT cannot change them.
    defaults = {"alert": False, "max_parallel_tasks": 0}
    after = {key: value for key, value in desired.items() if key not in ("demo", "type")}
    before = {key: current.get(key, defaults.get(key)) for key in after}

    payload = {
        key: current[key]
        for key in ("name", "alert", "alert_chat", "max_parallel_tasks", "type", "default_secret_storage_id")
        if key in current
    }
    payload.update(after)
    payload["id"] = project_id
    return before, after, payload
