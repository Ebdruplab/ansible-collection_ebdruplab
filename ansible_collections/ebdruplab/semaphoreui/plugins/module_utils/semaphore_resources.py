# SPDX-License-Identifier: MIT
"""Project-scoped name resolution and create-if-missing behavior."""

import json

from .semaphore_api import sanitize_check_mode_value
from .semaphore_endpoint import Semaphore

RESOURCES = {
    "environment": "environment",
    "inventory": "inventory",
    "key": "keys",
    "repository": "repositories",
    "template": "templates",
    "view": "views",
}
LOOKUP_RESOURCES = {**RESOURCES, "integration": "integrations", "schedule": "schedules"}


def canonical_json(value):
    """Compare JSON by content without changing the representation sent to Semaphore."""
    if value in ("", None):
        return "{}"
    try:
        return json.dumps(json.loads(value) if isinstance(value, str) else value, sort_keys=True)
    except ValueError:
        return value


def equal_json(left, right):
    """Skip parsing identical strings and inherited values. JSON distinguishes true from 1."""
    if left is right or (isinstance(left, str) and left == right):
        return True
    return canonical_json(left) == canonical_json(right)


def resource_path(kind):
    return "/project/{project_id}/" + LOOKUP_RESOURCES[kind]


def find_unique(api, kind, name):
    if api.params["project_id"] <= 0:
        api.module.fail_json(msg="Supply a positive project ID.")
    field = "title" if kind == "view" else "name"
    return api.lookup(resource_path(kind), {field: name}, parents=("project_id",))


def create_api(**options):
    return Semaphore(
        {
            "project_id": {"type": "int", "required": True},
            "state": {"type": "str", "choices": ["present", "create"], "default": "present"},
            **options,
        },
        sensitive=True,
    )


def public_result(kind, item):
    if kind == "key":
        return {k: item[k] for k in ("id", "project_id", "name", "type") if k in item}
    return item


def create_if_missing(api, kind, payload):
    """Return only on creation, so template post-processing never edits an existing match."""
    if api.params["project_id"] <= 0:
        api.module.fail_json(msg="Supply a positive project ID.")
    field = "title" if kind == "view" else "name"
    if api.params["state"] == "present":
        current = find_unique(api, kind, payload.get(field))
        if current is not None:
            if kind == "key" and current.get("type") != payload["type"]:
                api.module.fail_json(msg="A key with that name already exists with a different type.")
            api.module.exit_json(changed=False, status=200, **{kind: public_result(kind, current)})
    if api.module.check_mode:
        api.module.exit_json(
            changed=True,
            check_mode=True,
            skipped_execution=True,
            planned={field: payload.get(field), "project_id": api.params["project_id"]},
        )
    result, status, _ = api.call("POST", resource_path(kind), body=payload)
    if status not in (200, 201) or not isinstance(result, dict):
        api.module.fail_json(
            msg="Unexpected create response. Check the project before retrying.", status=status
        )
    return public_result(kind, result), status


def update_resource(api, kind, desired, fields, required):
    """Compare only managed fields, then build a full replacement from writable fields."""
    identifier = kind + "_id"
    path = resource_path(kind) + "/{" + identifier + "}"
    identity = {"id": api.params[identifier], "project_id": api.params["project_id"]}
    if any(v <= 0 for v in identity.values()):
        api.module.fail_json(msg="Supply positive project and resource IDs.")
    current, status, _ = api.fetch(path, dict)
    if status != 200 or any(current.get(k, v) != v for k, v in identity.items()):
        api.module.fail_json(msg="Mismatched or incomplete resource response.", status=status)
    if kind == "inventory" and "inventory_file" in desired:
        if desired.get("type", current.get("type")) != "file":
            api.module.fail_json(msg="inventory_file requires a file inventory.")
        desired["inventory"] = desired.pop("inventory_file")
    payload = {k: current[k] for k in fields if k in current}
    payload.update(desired)
    payload.update(identity)
    if any(payload.get(k) in (None, "") for k in required):
        api.module.fail_json(msg=f"Incomplete {kind}. Supply the missing fields or check read permissions.")
    if kind == "inventory":
        if payload["type"] == "file" and (not payload.get("inventory") or not payload.get("repository_id")):
            api.module.fail_json(msg="A file inventory requires a repository and path.")
        if payload["type"] in ("static", "static-yaml") and current.get("type") == "file":
            payload["repository_id"] = None
    changed = any(current.get(k) != v for k, v in desired.items())
    if api.module.check_mode:
        api.module.exit_json(
            changed=changed,
            check_mode=True,
            before=sanitize_check_mode_value({k: current.get(k) for k in desired}),
            after=sanitize_check_mode_value(desired),
        )
    if not changed:
        api.module.exit_json(changed=False, status=status, **{kind: sanitize_check_mode_value(current)})
    data, status, _ = api.call("PUT", path, body=payload)
    if data is None:
        data = payload if kind == "inventory" else {}
    api.module.exit_json(changed=True, status=status, **{kind: data})
