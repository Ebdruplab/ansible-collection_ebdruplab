#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: user_options
short_description: Read or set user options
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "Read all options or set one key. User values must be JSON encoded strings. Valid keys include C(lang) and C(nav.unpinnedItems)."
  - "Use C(no_log=true) on tasks handling sensitive data, including registered results."
  - "Required parameters by operation are listed below."
  - "For C(set) supply O(key), O(value)."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  operation:
    description: "Operation to perform."
    type: str
    required: true
    choices: ["get", "set"]
  key:
    description: "Option key to set."
    type: str
  value:
    description: "Option value in the wire format used by Semaphore."
    type: str
"""

EXAMPLES = r"""
- name: Read or set user options
  ebdruplab.semaphoreui.user_options:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    operation: get
  register: user_options_result
  no_log: true

- name: Read or set user options
  ebdruplab.semaphoreui.user_options:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    operation: set
    key: lang
    value: '"en"'
  register: user_options_result
  no_log: true
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
options:
  description: "Semaphore options."
  type: dict
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            operation=dict(type="str", required=True, choices=["get", "set"]),
            key=dict(type="str"),
            value=dict(type="str", no_log=True),
        ),
        sensitive=True,
        required_if=[
            ["operation", "set", ["key", "value"]],
        ],
    )
    p = api.params
    path = "/user/options"
    current, status, _ = api.fetch(path, dict)
    if p["operation"] == "get":
        api.module.exit_json(changed=False, status=status, options=current)
    else:
        body = {"key": p["key"], "value": p["value"]}
        api.write("POST", path, body=body, changed=current.get(p["key"]) != p["value"])


if __name__ == "__main__":
    main()
