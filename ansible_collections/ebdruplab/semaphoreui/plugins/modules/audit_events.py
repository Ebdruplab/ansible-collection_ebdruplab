#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: audit_events
short_description: Read or export the instance audit log
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "Read or export the instance audit log."
  - "Use C(no_log=true) on tasks handling sensitive data, including registered results."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  filters:
    description: "Query parameters, including before or after cursors and optional Pro filters. List values are repeated."
    type: dict
  format:
    description: "Return a JSON page or export the log as text. Export requires Pro."
    type: str
    choices: ["json", "csv", "jsonl"]
    default: "json"
"""

EXAMPLES = r"""
- name: Read or export the instance audit log
  ebdruplab.semaphoreui.audit_events:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
  register: audit_events_result
  no_log: true
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
page:
  description: "Events with older and newer cursors."
  type: dict
  returned: when the API returns this result
export:
  description: "Semaphore export."
  type: str
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            filters=dict(type="dict"),
            format=dict(type="str", choices=["json", "csv", "jsonl"], default="json"),
        ),
        sensitive=True,
    )
    query = dict(api.params["filters"] or {})
    if "before" in query and "after" in query:
        api.module.fail_json(msg="Select only one audit cursor.")
    if api.params["format"] == "json":
        api.read("/audit/events", "page", dict, query=query)
    else:
        query["format"] = api.params["format"]
        api.read("/audit/events/export", "export", str, query=query, text=True)


if __name__ == "__main__":
    main()
