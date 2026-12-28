# SPDX-License-Identifier: MIT
"""Project-scoped name resolution and create-if-missing behavior."""

import json

from .semaphore_endpoint import Semaphore

RESOURCES = {
    "environment": "environment",
    "inventory": "inventory",
    "key": "keys",
    "repository": "repositories",
    "template": "templates",
    "view": "views",
}


def resource_path(kind):
    return "/project/{project_id}/" + RESOURCES[kind]


def resource_records(api, kind):
    """Treat a JSON null slice as empty, but never create after a broken or partial read."""
    if api.params["project_id"] <= 0:
        api.module.fail_json(msg="Supply a positive project ID.")
    raw, status, headers = api.call("GET", resource_path(kind), text=True)
    if status != 200 or headers.get("X-Has-Next", "").lower() == "true":
        api.module.fail_json(msg="Expected a complete resource list.", status=status)
    try:
        records = json.loads(raw)
    except (TypeError, ValueError):
        api.module.fail_json(msg="Invalid resource list from Semaphore.", status=status)
    if records is None:
        return []
    field = "title" if kind == "view" else "name"
    if not isinstance(records, list) or any(
        not isinstance(row, dict)
        or not isinstance(row.get(field), str)
        or row.get("project_id", api.params["project_id"]) != api.params["project_id"]
        for row in records
    ):
        api.module.fail_json(msg="Unexpected resource list from Semaphore.", status=status)
    return records


def find_unique(api, kind, name):
    if not isinstance(name, str) or not name.strip():
        api.module.fail_json(msg="Supply a non-empty resource name or view title.")
    field = "title" if kind == "view" else "name"
    matches = [row for row in resource_records(api, kind) if row[field] == name]
    if len(matches) > 1:
        api.module.fail_json(
            msg="Several resources have this name. Resolve duplicates or use an ID-based module."
        )
    if not matches:
        return None
    item = matches[0]
    if type(item.get("id")) is not int or item["id"] <= 0:
        api.module.fail_json(msg="The matching resource has no valid ID.")
    return item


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
