# SPDX-License-Identifier: MIT
"""Shared planning for project environments and their write-only secrets."""

import json

from .semaphore_api import sanitize_check_mode_value
from .semaphore_endpoint import Semaphore
from .semaphore_resources import canonical_json, create_api, find_unique, resource_path

TYPES = {"env": "env", "var": "var", "json": "var", "extra_vars": "var", "extra_variables": "var"}
WRITABLE = (
    "name",
    "password",
    "env",
    "json",
    "secret_storage_id",
    "secret_storage_key_prefix",
    "sync_enabled",
    "sync_interval",
    "sync_paths",
)


def environment_client(create):
    spec = dict(
        type="dict",
        required=True,
        mutually_exclusive=[["json", "extra_variables"]],
        options=dict(
            name=dict(type="str", required=create),
            password=dict(type="str", no_log=True),
            env=dict(type="raw"),
            json=dict(type="raw"),
            extra_variables=dict(type="raw"),
            secrets=dict(
                type="list",
                elements="dict",
                options=dict(
                    id=dict(type="int"),
                    name=dict(type="str", required=True),
                    secret=dict(type="str", required=True, no_log=True),
                    type=dict(type="str", required=True, choices=list(TYPES)),
                ),
            ),
        ),
    )
    if create:
        return create_api(environment=spec, lookup_name=dict(type="str"), id=dict(type="int"))
    return Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            environment=spec,
            environment_id=dict(type="int", required=True),
        ),
        sensitive=True,
    )


def bucket(api, value):
    if isinstance(value, dict):
        return json.dumps(value)
    if isinstance(value, str):
        try:
            json.loads(value)
            return value
        except ValueError:
            pass
    api.module.fail_json(msg="Environment variables must be a dictionary or valid JSON.")


def secret_changes(api, requested, current, *, rotate):
    """POST-like creation ensures existence. Only explicit updates rotate stored values."""
    existing = {}
    for item in current or []:
        if not isinstance(item, dict) or not item.get("name") or item.get("type") not in TYPES:
            api.module.fail_json(msg="Unexpected secret metadata in the environment.")
        key = (item["name"], TYPES[item["type"]])
        if key in existing or type(item.get("id")) is not int or item["id"] <= 0:
            api.module.fail_json(msg="Invalid or ambiguous secret metadata in the environment.")
        existing[key] = item["id"]
    seen = set()
    changes = []
    for item in requested:
        key = (item["name"], TYPES[item["type"]])
        if not key[0].strip() or not item["secret"] or key in seen:
            api.module.fail_json(msg="Supply unique secret names per bucket and non-empty values.")
        seen.add(key)
        if key in existing and not rotate:
            continue
        identifier = item.get("id") or existing.get(key)
        entry = dict(name=key[0], type=key[1], secret=item["secret"], operation="create")
        if rotate and identifier:
            entry.update(id=identifier, operation="update")
        changes.append(entry)
    return changes


def manage_environment(*, create):
    api = environment_client(create)
    p = api.params
    desired = {key: value for key, value in p["environment"].items() if value is not None}
    if "extra_variables" in desired:
        desired["json"] = desired.pop("extra_variables")
    for key in ("env", "json"):
        if key in desired:
            desired[key] = bucket(api, desired[key])
    path = resource_path("environment")
    identifier = p.get("id") if create else p["environment_id"]
    if p["project_id"] <= 0 or (identifier is not None and identifier <= 0):
        api.module.fail_json(msg="Supply positive project and environment IDs.")
    if create:
        if p["state"] == "create" and identifier is not None:
            api.module.fail_json(msg="id is only valid when state=present.")
        if p["state"] == "present" and identifier is None:
            match = find_unique(api, "environment", p["lookup_name"] or desired["name"])
            if match:
                identifier = match["id"]

    current = {}
    identity = {"project_id": p["project_id"]}
    if identifier is not None:
        path += f"/{identifier}"
        identity["id"] = identifier
        current, status, _ = api.fetch(path, dict)
        if (
            status != 200
            or not current.get("name")
            or any(current.get(k, v) != v for k, v in identity.items())
        ):
            api.module.fail_json(msg="Incomplete or mismatched environment response.", status=status)
    if "secrets" in desired:
        changes = secret_changes(api, desired.pop("secrets"), current.get("secrets"), rotate=not create)
        if changes:
            desired["secrets"] = changes
    payload = {key: current[key] for key in WRITABLE if key in current}
    payload.update(identity)
    payload.update(desired)
    for entry in desired.get("secrets", []):
        payload.setdefault("env" if entry["type"] == "env" else "json", "{}")

    before = {key: current.get(key) for key in desired}
    changed = not current or any(
        canonical_json(before[key]) != canonical_json(value)
        if key in ("env", "json")
        else before[key] != value
        for key, value in desired.items()
    )
    if api.module.check_mode:
        if current:
            api.module.exit_json(
                changed=changed,
                check_mode=True,
                before=sanitize_check_mode_value(before),
                after=sanitize_check_mode_value(desired),
            )
        api.module.exit_json(
            changed=True,
            check_mode=True,
            skipped_execution=True,
            planned={"project_id": p["project_id"], "name": desired["name"]},
        )
    if not changed:
        api.module.exit_json(changed=False, environment=sanitize_check_mode_value(current), status=200)
    data, status, _ = api.call("PUT" if current else "POST", path, body=payload)
    if current and data is None and status == 204:
        data = payload
    if not isinstance(data, dict):
        api.module.fail_json(msg="Unexpected response. Check the environment before retrying.", status=status)
    api.module.exit_json(changed=True, environment=sanitize_check_mode_value(data), status=status)
