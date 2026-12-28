# SPDX-License-Identifier: MIT
"""Project list reads shared by the read-only audits."""

import json

from .semaphore_endpoint import Semaphore
from .semaphore_resources import RESOURCES as NAMED

PROJECT = "/project/{project_id}/"
ROUTES = {**NAMED, "integration": "integrations", "schedule": "schedules", "user": "users"}


def audit_client(**options):
    api = Semaphore({"project_id": {"type": "int", "required": True}, **options}, sensitive=True)
    if api.params["project_id"] <= 0:
        api.module.fail_json(msg="Supply a positive project ID.")
    return api


def project_records(api, kind):
    """Validate identities before using returned IDs in a path or reporting a finding."""
    raw, status, headers = api.call("GET", PROJECT + ROUTES[kind], text=True)
    if status != 200 or headers.get("X-Has-Next", "").lower() == "true":
        api.module.fail_json(msg=f"Incomplete {kind} list from Semaphore.", status=status)
    # A JSON null can represent an empty Go slice. A blank body is an incomplete read.
    try:
        records = json.loads(raw)
    except (TypeError, ValueError):
        api.module.fail_json(msg=f"Invalid {kind} list from Semaphore.", status=status)
    if records is None:
        return {}
    if not isinstance(records, list):
        api.module.fail_json(msg=f"Expected a list of {kind} records.", status=status)
    indexed = {}
    for item in records:
        identifier = item.get("id") if isinstance(item, dict) else None
        if type(identifier) is not int or identifier <= 0 or identifier in indexed:
            api.module.fail_json(msg=f"Invalid or duplicate ID in the {kind} list.", status=status)
        if item.get("project_id", api.params["project_id"]) != api.params["project_id"]:
            api.module.fail_json(msg=f"Unexpected project in the {kind} list.", status=status)
        indexed[identifier] = item
    return indexed
