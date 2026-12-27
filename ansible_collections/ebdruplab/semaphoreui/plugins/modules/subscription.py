#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: subscription
short_description: Read or administer a Semaphore subscription
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "Requires subscription management support. Activation, refresh and deletion are explicit actions."
  - "Use C(no_log=true) on tasks handling sensitive data, including registered results."
  - "Required parameters by operation are listed below."
  - "For C(activate) supply O(key)."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  operation:
    description: "Operation to perform."
    type: str
    required: true
    choices: ["get", "activate", "refresh", "delete"]
  key:
    description: "Subscription activation key."
    type: str
"""

EXAMPLES = r"""
- name: Read or administer a Semaphore subscription
  ebdruplab.semaphoreui.subscription:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    operation: get
  register: subscription_result
  no_log: true
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
subscription:
  description: "Subscription details with the license key removed."
  type: dict
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            operation=dict(type="str", required=True, choices=["get", "activate", "refresh", "delete"]),
            key=dict(type="str", no_log=True),
        ),
        sensitive=True,
        required_if=[
            ["operation", "activate", ["key"]],
        ],
    )
    op = api.params["operation"]
    if op == "get":
        data, status, _ = api.fetch("/subscription", dict)
        data.pop("key", None)
        api.module.exit_json(changed=False, status=status, subscription=data)
    elif op == "activate":
        api.write("POST", "/subscription", body={"key": api.params["key"]})
    elif op == "refresh":
        api.write("POST", "/subscription/refresh")
    else:
        api.write("DELETE", "/subscription")


if __name__ == "__main__":
    main()
