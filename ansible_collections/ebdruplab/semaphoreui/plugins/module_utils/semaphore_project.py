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
        return {"roles": list(dict.fromkeys(roles))}

    role = (user.get("role") or "").strip().lower().replace("-", " ").replace("_", " ")
    if role in ("task runner", "taskrunner"):
        role = "task_runner"
    if role not in ("owner", "manager", "task_runner", "guest"):
        module.fail_json(
            msg="Choose Owner, Manager, Task Runner or Guest, or supply user.roles with role slugs."
        )
    return {"role": role}


MEMBERS = "/project/{project_id}/users"


def membership(api, user_id):
    """The member list includes manual roles. The item GET only returns a user profile."""
    item = api.lookup(MEMBERS, {"id": user_id}, parents=("project_id",))
    if item is None:
        return None
    roles = item.get("roles")
    if roles is None and item.get("role"):
        roles = [item["role"]]
    if not isinstance(roles, list) or not all(isinstance(role, str) and role for role in roles):
        api.module.fail_json(msg="Missing or invalid project member roles.")
    return set(roles)


def manage_membership(api, *, create):
    p = api.params
    user_id = p["user"]["user_id"] if create else p["user_id"]
    payload = membership_roles(api.module)
    desired = set(payload["roles"]) if "roles" in payload else {payload["role"]}
    existing = membership(api, user_id)
    assignment = dict(payload, project_id=p["project_id"], user_id=user_id)
    if existing == desired:
        api.module.exit_json(changed=False, status=200, user=assignment)
    if create:
        if existing:
            api.module.fail_json(
                msg="This member has different roles. Use project_user_update to replace them."
            )
        payload["user_id"] = user_id
        if api.module.check_mode:
            api.module.exit_json(changed=True, check_mode=True, skipped_execution=True)
        data, status, _ = api.call("POST", MEMBERS, body=payload)
        api.module.exit_json(changed=True, status=status, user=data or assignment)
    if existing is None:
        api.module.fail_json(msg="User is not a project member. Use project_user_create first.")
    api.write("PUT", MEMBERS + "/{user_id}", body=payload)
