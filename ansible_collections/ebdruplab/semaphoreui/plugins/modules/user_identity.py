#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: user_identity
short_description: List or unlink external identities for a user
version_added: "5.0.0"
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - "List external identities or unlink a matching provider if it is still linked."
  - "Required parameters by operation are listed below."
  - "For C(unlink) supply O(identity_type), O(provider)."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  user_id:
    description: "ID of the user."
    type: int
    required: true
  operation:
    description: "Operation to perform."
    type: str
    required: true
    choices: ["list", "unlink"]
  identity_type:
    description: "External identity type."
    type: str
    choices: ["ldap", "oidc"]
  provider:
    description: "Identity provider name."
    type: str
"""

EXAMPLES = r"""
- name: List or unlink external identities for a user
  ebdruplab.semaphoreui.user_identity:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    user_id: 1
    operation: list
  register: user_identity_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
identities:
  description: "Semaphore identities."
  type: list
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            user_id=dict(type="int", required=True),
            operation=dict(type="str", required=True, choices=["list", "unlink"]),
            identity_type=dict(type="str", choices=["ldap", "oidc"]),
            provider=dict(type="str"),
        ),
        required_if=[
            ["operation", "unlink", ["identity_type", "provider"]],
        ],
    )
    path = "/users/{user_id}/identities"
    if api.params["operation"] == "list":
        api.read(path, "identities", list)
    else:
        match = {"type": api.params["identity_type"], "provider": api.params["provider"]}
        existing = api.lookup(path, match, parents=("user_id",), identifier="provider")
        api.delete(path + "/{identity_type}/{provider}", present=existing is not None)


if __name__ == "__main__":
    main()
