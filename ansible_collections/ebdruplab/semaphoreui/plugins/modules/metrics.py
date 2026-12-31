#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: metrics
short_description: Fetch Prometheus metrics with dedicated HTTP Basic credentials
version_added: "5.0.0"
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - "Enable metrics and configure the metrics credentials on Semaphore. API tokens do not authenticate this endpoint."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
options:
  username:
    description: "Metrics username."
    type: str
    required: true
  password:
    description: "Metrics password."
    type: str
    required: true
"""

EXAMPLES = r"""
- name: Fetch Prometheus metrics with dedicated HTTP Basic credentials
  ebdruplab.semaphoreui.metrics:
    host: http://localhost
    port: 3000
    username: prometheus
    password: '{{ semaphore_metrics_password }}'
  register: metrics_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
metrics:
  description: "Semaphore metrics."
  type: str
  returned: when the API returns this result
"""

from base64 import b64encode

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            username=dict(type="str", required=True),
            password=dict(type="str", required=True, no_log=True),
        ),
        authenticated=False,
    )
    raw = (api.params["username"] + ":" + api.params["password"]).encode("utf-8")
    headers = {"Authorization": "Basic " + b64encode(raw).decode("ascii"), "Accept-Encoding": "gzip"}
    api.read("/metrics", "metrics", str, text=True, headers=headers)


if __name__ == "__main__":
    main()
