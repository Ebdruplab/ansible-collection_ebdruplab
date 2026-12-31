# SPDX-License-Identifier: MIT
"""Plan integration and nested rule writes from explicit fields and current state."""

import json

from .semaphore_endpoint import Semaphore
from .semaphore_resources import create_api, create_if_missing, equal_json

INTEGRATIONS = "/project/{project_id}/integrations"
AUTH = {
    "None": "",
    "GitHub Webhooks": "github",
    "Bitbucket Webhooks": "bitbucket",
    "Token": "token",
    "HMAC": "hmac",
    "BasicAuth": "basic",
    "none": "",
    "github": "github",
    "github_webhooks": "github",
    "bitbucket": "bitbucket",
    "bitbucket_webhooks": "bitbucket",
    "token": "token",
    "hmac": "hmac",
    "basic": "basic",
}
HEADERS = {"token": "token", "hmac": "X-Hub-Signature-256"}


def supplied(values):
    return {k: v for k, v in values.items() if v is not None}


def comparable_integration(payload):
    """Normalize defaults and separate the environment for lazy JSON comparison."""
    fields = supplied(payload)
    environment = None
    fields.setdefault("auth_method", "")
    if fields.get("workflow_id"):
        fields.pop("task_params", None)
    elif isinstance(fields.get("task_params", {}), dict):
        task = {"diff": False, "dry_run": False, **fields.get("task_params", {})}
        environment = task.pop("environment", None)
        fields["task_params"] = task
    return fields, environment


def update(api, path, key, identifier, parent, fields, desired):
    current, status, _ = api.fetch(path, dict)
    identity = {"id": api.params[identifier], parent: api.params[parent]}
    if status != 200 or not current.get("name") or any(current.get(k, v) != v for k, v in identity.items()):
        api.module.fail_json(msg="Unexpected resource identity in the update response.")
    payload = {k: current[k] for k in fields if k in current}
    if key == "integration":
        before, old_env = comparable_integration(payload)
        integration_fields(api, payload, desired, create=False)
        after, new_env = comparable_integration(payload)
        changed = before != after or not equal_json(old_env, new_env)
    else:
        changed = any(payload.get(k) != v for k, v in desired.items())
        payload.update(desired)
    if not changed:
        api.module.exit_json(changed=False, status=status, **{key: current})
    if api.module.check_mode:
        api.module.exit_json(changed=True, check_mode=True, skipped_execution=True)
    payload.update(identity)
    data, status, _ = api.call("PUT", path, body=payload)
    api.module.exit_json(changed=True, status=status, **{key: data or payload})


def integration_fields(api, payload, desired, *, create):
    """Preserve omitted task options and switch targets without retaining both IDs."""
    task = supplied(desired.pop("task_params", None) or {})
    old_method = payload.get("auth_method")
    if "auth_method" in desired:
        desired["auth_method"] = AUTH[desired["auth_method"]]
    payload.update(desired)
    method = payload.get("auth_method")
    if method in HEADERS:
        changed_method = old_method != method
        if changed_method or "auth_header" in desired:
            header = desired.get("auth_header", "")
            payload["auth_header"] = header if header.strip() else HEADERS[method]
    elif "auth_method" in desired or create:
        if payload.get("auth_header"):
            payload["auth_header"] = ""
        if not method and payload.get("auth_secret_id") is not None:
            payload["auth_secret_id"] = None
    if "workflow_id" in desired:
        payload.pop("template_id", None)
    if "template_id" in desired:
        payload.pop("workflow_id", None)
    if payload.get("workflow_id") is not None:
        payload.pop("task_params", None)
    elif create or task:
        existing = payload.get("task_params") or {}
        if not isinstance(existing, dict):
            api.module.fail_json(msg="Invalid task parameters in the current integration.")
        if isinstance(task.get("environment"), (dict, list)):
            task["environment"] = json.dumps(task["environment"])
        defaults = {"debug_level": 4, "diff": False, "dry_run": False} if create else {}
        payload["task_params"] = {**defaults, **existing, **task}


def manage_integration(*, create):
    fields = dict(
        name=dict(type="str", required=create),
        template_id=dict(type="int"),
        workflow_id=dict(type="int"),
        auth_method=dict(type="str", choices=list(AUTH)),
        auth_header=dict(type="str"),
        auth_secret_id=dict(type="int"),
        task_params=dict(
            type="dict",
            options=dict(
                diff=dict(type="bool", default=False if create else None),
                dry_run=dict(type="bool", default=False if create else None),
                environment=dict(type="raw", no_log=True),
                params=dict(type="dict", no_log=True),
            ),
        ),
    )
    targets = [["template_id", "workflow_id"]]
    spec = dict(type="dict", required=True, options=fields, mutually_exclusive=targets)
    if create:
        spec["required_one_of"] = targets
        api = create_api(integration=spec)
        payload = {"project_id": api.params["project_id"], "searchable": False}
        integration_fields(api, payload, supplied(api.params["integration"]), create=True)
        integration, status = create_if_missing(api, "integration", payload)
        api.module.exit_json(changed=True, integration=integration, status=status)
    else:
        api = Semaphore(
            dict(
                project_id=dict(type="int", required=True),
                integration_id=dict(type="int", required=True),
                integration=spec,
            ),
            sensitive=True,
        )
        update(
            api,
            INTEGRATIONS + "/{integration_id}",
            "integration",
            "integration_id",
            "project_id",
            (*fields, "searchable"),
            supplied(api.params["integration"]),
        )


def manage_rule(option, fields, *, create):
    """Both extraction module names use the same endpoint, with distinct result keys."""
    matcher = option == "matcher"
    path = INTEGRATIONS + "/{integration_id}/" + ("matchers" if matcher else "values")
    identifier = "matcher_id" if matcher else "extractvalue_id"
    key = "extracted_value" if option == "value" else option
    options = {
        "integration_id": dict(type="int", required=True),
        option: dict(type="dict", required=True, options=fields),
    }
    if option == "extraction" and create:
        options[option]["aliases"] = ["value"]
    if create:
        api = create_api(**options)
    else:
        options[identifier] = dict(type="int", required=True)
        if not matcher:
            options[identifier]["aliases"] = ["value_id"]
        options["project_id"] = dict(type="int", required=True)
        api = Semaphore(options, sensitive=True)
    p = api.params
    if p["project_id"] <= 0 or p["integration_id"] <= 0:
        api.module.fail_json(msg="Supply positive project and integration IDs.")
    desired = supplied(p[option])
    if option == "extraction" and "variable_type" in desired:
        kind = desired["variable_type"].strip().lower()
        if kind in ("env", "environment"):
            desired["variable_type"] = "environment"
        elif kind in ("var", "json", "extra_vars", "extra_variables"):
            desired["variable_type"] = "json"
        elif kind == "task":
            desired["variable_type"] = kind
        elif create:
            api.module.fail_json(msg="Invalid extraction variable type.")
    if not create:
        if not desired and not matcher:
            api.module.fail_json(msg="Supply at least one extraction field.")
        update(api, path + "/{" + identifier + "}", key, identifier, "integration_id", fields, desired)
        return
    required = ("name", "match_type", "method") if matcher else ("name", "key", "variable")
    if any(not desired.get(k, "").strip() for k in required):
        api.module.fail_json(msg="Supply non-empty required rule fields.")
    if matcher and desired["match_type"] == "body" and not desired.get("body_data_type"):
        desired["body_data_type"] = "json"
    if p["state"] == "present":
        current = api.lookup(path, {"name": desired["name"]}, parents=("project_id", "integration_id"))
        if current is not None:
            api.module.exit_json(changed=False, status=200, **{key: current})
    desired["integration_id"] = p["integration_id"]
    api.write("POST", path, key=key, body=desired)


def delete_rule(api, identifier):
    """Use the list since a missing item GET can return 400 and older DELETEs can silently fail."""
    path = INTEGRATIONS + "/{integration_id}/" + ("matchers" if identifier == "matcher_id" else "values")
    match = {"id": api.params[identifier]}
    parents = ("project_id", "integration_id")
    current = api.lookup(path, match, parents=parents)
    if current is None or api.module.check_mode:
        api.delete(path + "/{" + identifier + "}", present=current is not None)
    _, status, _ = api.call("DELETE", path + "/{" + identifier + "}", allow_not_found=True)
    if api.lookup(path, match, parents=parents) is not None:
        api.module.fail_json(
            msg="Semaphore acknowledged deletion but the rule is still present.", status=status
        )
    api.module.exit_json(changed=status != 404, deleted=status != 404, status=status)
