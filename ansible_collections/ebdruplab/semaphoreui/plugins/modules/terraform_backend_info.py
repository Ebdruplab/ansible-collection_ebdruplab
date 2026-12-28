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

from ..module_utils.semaphore_terraform import backend_client, validate_state


def main():
    api, headers = backend_client()
    state, status, _ = api.fetch("/terraform/{alias}", dict, headers=headers)
    validate_state(api, state)
    api.module.exit_json(changed=False, status=status, version=state["version"], serial=state["serial"])


if __name__ == "__main__":
    main()
