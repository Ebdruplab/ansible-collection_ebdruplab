# SPDX-License-Identifier: MIT
"""Project list reads shared by the read-only audits."""

from .semaphore_endpoint import Semaphore
from .semaphore_resources import LOOKUP_RESOURCES, RESOURCES

PROJECT = "/project/{project_id}/"
NAMED = RESOURCES
ROUTES = {**LOOKUP_RESOURCES, "user": "users"}


def audit_client(**options):
    api = Semaphore({"project_id": {"type": "int", "required": True}, **options}, sensitive=True)
    if api.params["project_id"] <= 0:
        api.module.fail_json(msg="Supply a positive project ID.")
    return api


def project_records(api, kind, *, fields=None):
    """Index a complete list, optionally retaining only selected fields or just IDs."""
    indexed = {}
    project_id = api.params["project_id"]
    for item in api.records(PROJECT + ROUTES[kind]):
        identifier = item.get("id")
        if type(identifier) is not int or identifier <= 0 or identifier in indexed:
            api.module.fail_json(msg=f"Invalid or duplicate ID in the {kind} list.", status=200)
        if item.get("project_id", project_id) != project_id:
            api.module.fail_json(msg=f"Unexpected project in the {kind} list.", status=200)
        if fields is not None:
            item = {key: item[key] for key in fields if key in item} if fields else None
        indexed[identifier] = item
    return indexed


def duplicate_groups(pairs):
    """Store a single ID until a second record has the same name or trigger."""
    first = {}
    duplicates = {}
    for key, identifier in pairs:
        if key not in first:
            first[key] = identifier
        elif key in duplicates:
            duplicates[key].append(identifier)
        else:
            duplicates[key] = [first[key], identifier]
    return sorted(duplicates.items())
