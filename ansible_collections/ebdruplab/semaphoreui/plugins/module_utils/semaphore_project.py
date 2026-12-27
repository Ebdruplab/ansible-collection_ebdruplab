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


def membership_roles(module):
    """Support the legacy display labels and the API's list of exact role slugs."""
    user = module.params["user"]
    if user.get("roles") is not None:
        roles = user["roles"]
        if not roles or any(not slug.strip() for slug in roles):
            module.fail_json(msg="user.roles must be a non-empty list of role slugs.")
        return {"roles": roles}

    role = (user.get("role") or "").strip().lower().replace("-", " ").replace("_", " ")
    if role in ("task runner", "taskrunner"):
        role = "task_runner"
    if role not in ("owner", "manager", "task_runner", "guest"):
        module.fail_json(msg="Choose Owner, Manager, Task Runner or Guest, or supply user.roles with role slugs.")
    return {"role": role}
