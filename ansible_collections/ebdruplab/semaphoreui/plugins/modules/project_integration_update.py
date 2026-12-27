#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

from ansible.module_utils.basic import AnsibleModule
from ..module_utils.semaphore_api import semaphore_put, get_auth_headers, exit_check_mode
import json

DOCUMENTATION = r"""
---
module: project_integration_update
short_description: Update a Semaphore project integration
version_added: "2.0.0"
description:
  - Updates an existing integration under a Semaphore project.
  - Auth methods match the UI labels.
  - C(auth_header) is only valid for C(Token) and C(HMAC); defaults to C(token) when those methods are used.
  - C(searchable) is always sent as C(false).
  - C(task_params.debug_level) is always forced to C(4); only C(diff) and C(dry_run) are user-settable (default C(false)).
options:
  host:
    description:
      - Base URL of the Semaphore server including scheme, e.g. C(http://localhost).
    type: str
    required: true
  port:
    description:
      - Port where the Semaphore API is exposed, e.g. C(3000).
    type: int
    required: true
  project_id:
    description:
      - ID of the project that owns the integration.
    type: int
    required: true
  integration_id:
    description:
      - ID of the integration to update.
    type: int
    required: true
  integration:
    description:
      - Fields to update on the integration.
    type: dict
    required: true
    suboptions:
      name:
        description:
          - New human-readable name for the integration.
        type: str
      template_id:
        description: Task template to trigger. Mutually exclusive with C(workflow_id).
        type: int
      workflow_id:
        description: Workflow to trigger on a workflow-enabled server.
        type: int
        version_added: "5.0.0"
      auth_method:
        description:
          - Authentication method (must match UI label exactly).
        type: str
        choices:
          - "None"
          - "GitHub Webhooks"
          - "Bitbucket Webhooks"
          - "Token"
          - "HMAC"
          - "BasicAuth"
      auth_header:
        description:
          - HTTP header that carries the auth secret. Only for C(Token) and C(HMAC). Defaults to C(token) if omitted.
        type: str
      auth_secret_id:
        description:
          - ID of the secret used by the selected auth method.
        type: int
      task_params:
        description:
          - Task behavior flags. C(debug_level) is forced to C(4).
        type: dict
        suboptions:
          diff:
            description:
              - Show diffs in task output.
            type: bool
            default: false
          dry_run:
            description:
              - Run in check mode (no changes).
            type: bool
            default: false
  session_cookie:
    description:
      - Session cookie for authentication. Use this or C(api_token).
    type: str
    required: false
    no_log: true
  api_token:
    description:
      - API token for authentication. Use this or C(session_cookie).
    type: str
    required: false
    no_log: true
  validate_certs:
    description:
      - Validate TLS certificates when using HTTPS.
    type: bool
    default: true
author:
  - "Kristian Ebdrup (@kris9854)"
"""

EXAMPLES = r"""
- name: Update integration (switch to Token auth and enable diff)
  ebdruplab.semaphoreui.project_integration_update:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 226
    integration_id: 1
    integration:
      name: "Example Integration name"
      template_id: 1
      auth_method: "Token"
      auth_header: "token"   # only for Token/HMAC; defaults to "token"
      auth_secret_id: 3
      task_params:
        diff: true
        dry_run: false
"""

RETURN = r"""
integration:
  description:
    - Server response (if any). When the API returns 204, this contains the payload sent.
  type: dict
  returned: success
status:
  description:
    - HTTP status code (204 or 200 on success).
  type: int
  returned: always
"""

# UI label -> API value
AUTH_MAP = {
    "None": "none",
    "GitHub Webhooks": "github_webhooks",
    "Bitbucket Webhooks": "bitbucket_webhooks",
    "Token": "token",
    "HMAC": "hmac",
    "BasicAuth": "basic",
}

# Accept common slugs/aliases too (for runtime normalization & choices)
AUTH_SLUGS = {
    "none": "none",
    "github": "github_webhooks",
    "github_webhooks": "github_webhooks",
    "bitbucket": "bitbucket_webhooks",
    "bitbucket_webhooks": "bitbucket_webhooks",
    "token": "token",
    "hmac": "hmac",
    "basic": "basic",
}

def _normalize_task_params(tp):
    if not tp:
        return {"debug_level": 4, "diff": False, "dry_run": False}
    return {
        "debug_level": 4,                       # always 4
        "diff": bool(tp.get("diff", False)),
        "dry_run": bool(tp.get("dry_run", False)),
    }

def _opt_int(module, obj, key):
    if key in obj and obj[key] is not None:
        try:
            obj[key] = int(obj[key])
        except Exception:
            module.fail_json(msg=f"{key} must be an integer")

def _normalize_auth_method(module, value):
    """
    Accept either UI labels (from AUTH_MAP) or slugs/aliases (from AUTH_SLUGS).
    Returns API slug or fails.
    """
    if value is None:
        return None
    if value in AUTH_MAP:
        return AUTH_MAP[value]
    if value in AUTH_SLUGS:
        return AUTH_SLUGS[value]
    # already a valid slug value?
    if value in set(AUTH_MAP.values()):
        return value
    module.fail_json(msg=f"Unsupported auth_method: {value}")

def main():
    # Allow both labels and slugs as choices so validation doesn't fail early
    auth_choices = list(AUTH_MAP.keys()) + list(AUTH_SLUGS.keys())

    module = AnsibleModule(
        argument_spec=dict(
            host=dict(type="str", required=True),
            port=dict(type="int", required=True),
            project_id=dict(type="int", required=True),
            integration_id=dict(type="int", required=True),
            integration=dict(
                type="dict",
                required=True,
                mutually_exclusive=[["template_id", "workflow_id"]],
                options=dict(
                    name=dict(type="str", required=False),
                    template_id=dict(type="int", required=False),
                    workflow_id=dict(type="int"),
                    auth_method=dict(type="str", required=False, choices=auth_choices),
                    auth_header=dict(type="str", required=False),
                    auth_secret_id=dict(type="int", required=False),
                    task_params=dict(
                        type="dict",
                        required=False,
                        options=dict(
                            diff=dict(type="bool", required=False, default=False),
                            dry_run=dict(type="bool", required=False, default=False),
                        ),
                    ),
                ),
            ),
            session_cookie=dict(type="str", required=False, no_log=True),
            api_token=dict(type="str", required=False, no_log=True),
            validate_certs=dict(type="bool", default=True),
        ),
        required_one_of=[["session_cookie", "api_token"]],
        supports_check_mode=True,
    )

    host = module.params["host"].rstrip("/")
    port = module.params["port"]
    project_id = module.params["project_id"]
    integration_id = module.params["integration_id"]
    validate_certs = module.params["validate_certs"]

    payload = dict(module.params["integration"] or {})
    payload["project_id"] = project_id
    payload["id"] = integration_id
    payload["searchable"] = False                 # always false

    # Normalize ints if present
    _opt_int(module, payload, "template_id")
    _opt_int(module, payload, "auth_secret_id")

    # Normalize auth method (labels/slugs -> API slug)
    if "auth_method" in payload and payload["auth_method"] is not None:
        payload["auth_method"] = _normalize_auth_method(module, payload["auth_method"])

    # Normalize auth_header for token/hmac; ensure default even if None was passed
    if payload.get("auth_method") in ("token", "hmac"):
        default_header = "X-Hub-Signature-256" if payload["auth_method"] == "hmac" else "token"
        ah = payload.get("auth_header")
        payload["auth_header"] = ah if (isinstance(ah, str) and ah.strip()) else default_header
    else:
        payload.pop("auth_header", None)

    # Normalize task_params if provided
    if payload.get("workflow_id") is not None:
        payload.pop("task_params", None)
    elif "task_params" in payload:
        payload["task_params"] = _normalize_task_params(payload.get("task_params"))

    url = f"{host}:{port}/api/project/{project_id}/integrations/{integration_id}"
    headers = get_auth_headers(
        session_cookie=module.params.get("session_cookie"),
        api_token=module.params.get("api_token"),
    )
    headers["Content-Type"] = "application/json"
    headers.setdefault("Accept", "application/json")

    try:
        body = json.dumps(payload).encode("utf-8")
        if module.check_mode:
            exit_check_mode(module)

        response_body, status, _ = semaphore_put(
            url=url, body=body, headers=headers, validate_certs=validate_certs
        )

        if status == 204:
            module.exit_json(changed=True, integration=payload, status=status)

        if status != 200:
            text = response_body.decode() if isinstance(response_body, (bytes, bytearray)) else str(response_body)
            module.fail_json(msg=f"Failed to update integration: HTTP {status} - {text}", status=status)

        text = response_body.decode() if isinstance(response_body, (bytes, bytearray)) else response_body
        try:
            integration_obj = json.loads(text) if isinstance(text, str) else text
        except Exception:
            integration_obj = {"raw": text}

        module.exit_json(changed=True, integration=integration_obj, status=status)

    except Exception as e:
        module.fail_json(msg=str(e))

if __name__ == "__main__":
    main()
