# SPDX-License-Identifier: MIT
"""Basic authentication and state validation for the Terraform backend."""

from base64 import b64encode

from .semaphore_endpoint import Semaphore


def backend_client(**options):
    api = Semaphore(
        {
            **options,
            "alias": {"type": "str", "required": True, "no_log": True},
            "username": {"type": "str", "required": True},
            "password": {"type": "str", "required": True, "no_log": True},
        },
        authenticated=False,
        sensitive=True,
    )
    username, password = api.params["username"], api.params["password"]
    if not username or ":" in username or not password:
        api.module.fail_json(msg="Supply a backend username without a colon and a non-empty password.")
    credentials = b64encode(f"{username}:{password}".encode()).decode("ascii")
    return api, {
        "Authorization": "Basic " + credentials,
        "Content-Type": "application/json",
        "Accept-Encoding": "gzip",
    }


def validate_state(api, state):
    if not isinstance(state, dict) or any(
        type(state.get(k)) is not int or state[k] < 0 for k in ("version", "serial")
    ):
        api.module.fail_json(msg="Expected Terraform state with a version and serial.")
