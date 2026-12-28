#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

from ansible.module_utils.basic import AnsibleModule
from ..module_utils.semaphore_api import (
    semaphore_put,
    semaphore_get_json,
    get_auth_headers,
    sanitize_check_mode_value,
)
import json

DOCUMENTATION = r"""
---
module: project_environment_update
short_description: Update an existing environment in a Semaphore project
version_added: "1.0.0"
description:
  - "Updates an environment in a Semaphore project."
  - "Plain variables live in C(env) (environment vars) and C(json) (extra vars)."
  - "C(extra_variables) is an alias for C(json); provide one or the other."
  - "Secrets target C(env) or C(var). Aliases C(json), C(extra_vars), C(extra_variables) map to C(var)."
  - "Existing secrets are updated by ID (or by matching name and type); new secrets are created."
options:
  host:
    description:
      - "Base URL (scheme + host) of the Semaphore server, e.g. C(http://localhost)."
    type: str
    required: true
  port:
    description:
      - "Port where the Semaphore API is exposed, e.g. C(3000)."
    type: int
    required: true
  project_id:
    description:
      - "Project ID."
    type: int
    required: true
  environment_id:
    description:
      - "Environment ID to update."
    type: int
    required: true
  environment:
    description:
      - "Fields to update for the environment."
    type: dict
    required: true
    suboptions:
      name:
        description:
          - "New environment name."
        type: str
      password:
        description:
          - "Optional password (vault password)."
        type: str
      env:
        description:
          - "Environment variables. Accepts a dict or a valid JSON string."
        type: raw
      json:
        description:
          - "Extra variables. Accepts a dict or a valid JSON string."
        type: raw
      extra_variables:
        description:
          - "Alias of C(json). Provide either C(json) or C(extra_variables), not both."
        type: raw
      secrets:
        description:
          - "List of secret items to create or update."
          - "Each secret targets either C(env) or C(var). Aliases C(json), C(extra_vars), and C(extra_variables) map to C(var)."
        type: list
        elements: dict
        suboptions:
          id:
            description:
              - "Optional secret item ID."
            type: int
          name:
            description:
              - "Secret key name."
            type: str
            required: true
          secret:
            description:
              - "Secret value."
            type: str
            required: true
          type:
            description:
              - "Target bucket for the secret."
            type: str
            required: true
            choices:
              - env
              - var
              - json
              - extra_vars
              - extra_variables
  session_cookie:
    description:
      - "Session cookie for authentication. Use this or C(api_token)."
    type: str
    required: false
    no_log: true
  api_token:
    description:
      - "API token for authentication. Use this or C(session_cookie)."
    type: str
    required: false
    no_log: true
  validate_certs:
    description:
      - "Whether to validate TLS certificates when using HTTPS."
    type: bool
    default: true
author:
  - "Kristian Ebdrup (@kris9854)"
"""

EXAMPLES = r"""
- name: Set an environment variable
  ebdruplab.semaphoreui.project_environment_update:
    host: https://semaphore.example.org
    port: 443
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    environment_id: 42
    environment:
      env:
        APP_ENV: production
  no_log: true
"""

RETURN = r"""
environment:
  description: Existing or saved environment. Protect sensitive values with C(no_log=true).
  type: dict
  returned: success outside check mode
status:
  description: HTTP status code.
  type: int
  returned: success outside check mode
before:
  description: Original values for the requested fields with secrets masked.
  type: dict
  returned: when previewing an update in check mode
after:
  description: Planned values for the requested fields with secrets masked.
  type: dict
  returned: when previewing an update in check mode
"""

def _ensure_json_string(module, data, field):
    """If dict -> JSON string; if str -> must be valid JSON."""
    if field not in data or data[field] is None:
        return
    val = data[field]
    if isinstance(val, dict):
        try:
            data[field] = json.dumps(val)
        except Exception as e:
            module.fail_json(msg=f"Failed to serialize '{field}' to JSON: {e}")
    elif isinstance(val, str):
        try:
            json.loads(val)
        except Exception as e:
            module.fail_json(msg=f"Field '{field}' must be valid JSON or dict: {e}")
    else:
        module.fail_json(msg=f"Field '{field}' must be dict or JSON string.")

def _normalize_secret_type(stype):
    """Map aliases to API-accepted types: env | var."""
    return {
        "env": "env",
        "var": "var",
        "json": "var",
        "extra_vars": "var",
        "extra_variables": "var",
    }.get(stype)

def _normalize_secrets(module, secrets, existing_secrets=None):
    if secrets is None:
        return None
    if not isinstance(secrets, list):
        module.fail_json(msg="Field 'secrets' must be a list.")
    existing_by_name_and_type = {}
    for existing in existing_secrets or []:
        if not isinstance(existing, dict):
            continue
        existing_id = existing.get("id")
        existing_name = existing.get("name")
        existing_type = _normalize_secret_type(existing.get("type"))
        if isinstance(existing_id, int) and existing_id > 0 and existing_name and existing_type:
            existing_by_name_and_type[(existing_name, existing_type)] = existing_id

    out = []
    for i, s in enumerate(secrets):
        if not isinstance(s, dict):
            module.fail_json(msg=f"Secret at index {i} must be a dict.")
        name = s.get("name")
        stype = _normalize_secret_type(s.get("type"))
        sval = s.get("secret")
        if not name:
            module.fail_json(msg=f"Secret at index {i} missing 'name'.")
        if stype not in ("env", "var"):
            module.fail_json(msg=f"Secret '{name}' invalid type; use env/var (aliases json/extra_vars/extra_variables map to var).")
        if sval in (None, ""):
            module.fail_json(msg=f"Secret '{name}' missing 'secret' value.")
        existing_id = s.get("id")
        if not isinstance(existing_id, int) or existing_id <= 0:
            existing_id = existing_by_name_and_type.get((name, stype))

        entry = {
            "name": name,
            "secret": sval,
            "type": stype,
            "operation": "update" if existing_id else "create",
        }
        if existing_id:
            entry["id"] = existing_id
        out.append(entry)
    return out

def main():
    module = AnsibleModule(
        argument_spec=dict(
            host=dict(type='str', required=True),
            port=dict(type='int', required=True),
            project_id=dict(type='int', required=True),
            environment_id=dict(type='int', required=True),
            environment=dict(
                type='dict',
                required=True,
                options=dict(
                    name=dict(type='str', required=False),
                    password=dict(type='str', required=False, no_log=True),
                    env=dict(type='raw', required=False),
                    json=dict(type='raw', required=False),
                    extra_variables=dict(type='raw', required=False),
                    secrets=dict(
                        type='list', required=False, elements='dict',
                        options=dict(
                            id=dict(type='int', required=False),
                            name=dict(type='str', required=True),
                            secret=dict(type='str', required=True, no_log=True),
                            type=dict(type='str', required=True, choices=['env','var','json','extra_vars','extra_variables']),
                        )
                    ),
                ),
            ),
            session_cookie=dict(type='str', required=False, no_log=True),
            api_token=dict(type='str', required=False, no_log=True),
            validate_certs=dict(type='bool', default=True),
        ),
        required_one_of=[['session_cookie', 'api_token']],
        supports_check_mode=True
    )

    host = module.params["host"].rstrip("/")
    port = module.params["port"]
    project_id = module.params["project_id"]
    environment_id = module.params["environment_id"]
    # Ansible includes omitted dict suboptions as ``None``. Exclude them so a
    # name-only update does not clear unrelated fields in the PUT payload.
    env_update = {
        key: value
        for key, value in (module.params["environment"] or {}).items()
        if value is not None
    }
    validate_certs = module.params["validate_certs"]

    env_update["project_id"] = project_id
    env_update["id"] = environment_id

    # extra_variables -> json (mutually exclusive)
    has_json = env_update.get("json") is not None
    has_extra = env_update.get("extra_variables") is not None
    if has_json and has_extra:
        module.fail_json(msg="Provide either 'json' or 'extra_variables', not both.")
    if has_extra and not has_json:
        env_update["json"] = env_update.pop("extra_variables")

    _ensure_json_string(module, env_update, "env")
    _ensure_json_string(module, env_update, "json")

    url = f"{host}:{port}/api/project/{project_id}/environment/{environment_id}"
    headers = get_auth_headers(
        session_cookie=module.params.get("session_cookie"),
        api_token=module.params.get("api_token"),
    )
    headers["Content-Type"] = "application/json"
    headers.setdefault("Accept", "application/json")

    try:
        current_environment, response_body, get_status, _ = semaphore_get_json(
            url,
            headers=headers,
            validate_certs=validate_certs,
        )
        if get_status != 200 or not isinstance(current_environment, dict):
            module.fail_json(
                msg=f"Failed to fetch current environment state: HTTP {get_status}",
                status=get_status,
                response=response_body,
            )

        if "secrets" in env_update:
            env_update["secrets"] = _normalize_secrets(
                module,
                env_update.get("secrets"),
                current_environment.get("secrets"),
            )

        # PUT is a replacement in Semaphore. Start from the current mutable
        # fields so an update of one field cannot turn the resource into a new,
        # incomplete object on servers that require a full payload.
        payload = {"id": environment_id, "project_id": project_id}
        for field in ("name", "password", "env", "json"):
            if field in current_environment:
                payload[field] = current_environment[field]
        payload.update(env_update)

        # Ensure buckets exist if newly supplied secrets target them.
        if payload.get("secrets"):
            targets = {secret["type"] for secret in payload["secrets"]}
            if "env" in targets and "env" not in payload:
                payload["env"] = "{}"
            if "var" in targets and "json" not in payload:
                payload["json"] = "{}"

        before = {
            key: current_environment.get(key)
            for key in env_update.keys()
        }
        after = {
            key: payload.get(key)
            for key in env_update.keys()
        }
        changed = before != after

        if module.check_mode:
            module.exit_json(
                changed=changed,
                check_mode=True,
                before=sanitize_check_mode_value(before),
                after=sanitize_check_mode_value(after),
            )

        if not changed:
            module.exit_json(
                changed=False,
                environment=sanitize_check_mode_value(current_environment),
                status=200,
            )

        body = json.dumps(payload).encode("utf-8")

        response_body, status, _ = semaphore_put(
            url,
            body=body,
            headers=headers,
            validate_certs=validate_certs
        )

        if status == 204:
            module.exit_json(changed=True, environment=payload, status=status)

        if status != 200:
            error = response_body.decode() if isinstance(response_body, (bytes, bytearray)) else str(response_body)
            module.fail_json(msg=f"PUT failed with status {status}: {error}", status=status)

        text = response_body.decode() if isinstance(response_body, (bytes, bytearray)) else response_body
        try:
            updated_env = json.loads(text) if isinstance(text, str) else text
        except Exception:
            updated_env = {"raw": text}

        module.exit_json(changed=True, environment=updated_env, status=status)

    except Exception as e:
        module.fail_json(msg=str(e))

if __name__ == "__main__":
    main()
