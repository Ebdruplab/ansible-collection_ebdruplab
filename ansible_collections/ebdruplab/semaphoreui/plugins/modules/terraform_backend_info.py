#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: terraform_backend_info
short_description: Read Terraform HTTP backend state metadata by alias
notes:
  - Introduced in ebdruplab.semaphoreui 5.0.1.
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - Reads C(/api/terraform/{alias}) using the alias access key's HTTP Basic credentials.
  - Requires Semaphore Terraform backend support and a previously saved state.
  - The full state travels over the connection. Use HTTPS with certificate validation.
  - Returns the state format version and serial. Outputs and resource data are never returned.
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
options:
  alias:
    description: Terraform backend alias from C(project_terraform_alias).
    type: str
    required: true
  username:
    description: Backend access key login.
    type: str
    required: true
  password:
    description: Backend access key password.
    type: str
    required: true
"""

EXAMPLES = r"""
- name: Check the Terraform backend state serial
  ebdruplab.semaphoreui.terraform_backend_info:
    host: https://semaphore.example.org
    port: 443
    alias: "{{ backend_alias }}"
    username: "{{ backend_username }}"
    password: "{{ backend_password }}"
  register: backend
  no_log: true
"""

RETURN = r"""
serial:
  description: Revision number of the stored state.
  type: int
  returned: success
version:
  description: Format version of the stored state.
  type: int
  returned: success
status:
  description: HTTP status code.
  type: int
  returned: success
"""

from base64 import b64encode

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        {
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
    state, status, _ = api.fetch(
        "/terraform/{alias}", dict, headers={"Authorization": "Basic " + credentials}
    )
    if any(type(state.get(k)) is not int or state[k] < 0 for k in ("version", "serial")):
        api.module.fail_json(msg="Expected Terraform state with a version and serial.", status=status)
    api.module.exit_json(changed=False, status=status, version=state["version"], serial=state["serial"])


if __name__ == "__main__":
    main()
