# SPDX-License-Identifier: MIT
"""Shared reads for modules using the original Semaphore GET return formats."""

import json
from http.client import HTTPException
from urllib.parse import urlencode

from ansible.module_utils.basic import AnsibleModule

from .semaphore_api import get_auth_headers, semaphore_request_allow_status, server_url


def read_module(**options):
    return AnsibleModule(
        argument_spec=dict(
            host=dict(type="str", required=True),
            port=dict(type="int", required=True),
            session_cookie=dict(type="str", no_log=True),
            api_token=dict(type="str", no_log=True),
            validate_certs=dict(type="bool", default=True),
            **options,
        ),
        required_one_of=[["session_cookie", "api_token"]],
        supports_check_mode=True,
    )


def get_text(module, path, *, accept=None):
    """Expand integer IDs and encode optional list ordering on a fixed route."""
    params = module.params
    try:
        url = server_url(params) + path.format_map(params)
        query = {key: params[key] for key in ("sort", "order") if params.get(key)}
        if query:
            url += "?" + urlencode(query)
        headers = get_auth_headers(params["session_cookie"], params["api_token"])
        if accept:
            headers["Accept"] = accept
        body, status, _ = semaphore_request_allow_status(
            "GET", url, headers=headers, validate_certs=params["validate_certs"], read_status=200
        )
    except (OSError, HTTPException, ValueError) as exc:
        module.fail_json(msg=f"Semaphore GET {path} failed ({type(exc).__name__}).")
    if status != 200:
        module.fail_json(msg=f"Semaphore GET {path} failed with HTTP {status}.", status=status)
    return body


def get_json(module, path, *, empty_list=False, fallback=None):
    """Release the raw response before Ansible serializes the module result."""
    body = get_text(module, path, accept="application/json")
    if empty_list and not body:
        return []
    try:
        return json.loads(body)
    except ValueError:
        # Some older list modules historically accept non-JSON responses.
        if fallback is not None:
            return fallback
        module.fail_json(msg=f"Invalid JSON response from {path}.", status=200)
