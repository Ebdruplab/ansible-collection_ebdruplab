#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: info
short_description: Fetch information about Semaphore
version_added: "1.0.0"
description:
  - Returns the current version and update info for the Semaphore server.
options:
  host:
    description:
      - The URL or IP address of the Semaphore server.
    required: true
    type: str
  port:
    description:
      - The port on which the Semaphore API is running.
    required: true
    type: int
  session_cookie:
    description:
      - Session cookie used for authentication.
    required: false
    type: str
    no_log: true
  api_token:
    description:
      - API token used for authentication.
    required: false
    type: str
    no_log: true
  validate_certs:
    description:
      - Whether to validate TLS certificates.
    required: false
    type: bool
    default: true
author:
  - "Kristian Ebdrup (@kris9854)"
"""

EXAMPLES = r"""
- name: Get Semaphore info
  ebdruplab.semaphoreui.info:
    host: http://localhost
    port: 3000
    api_token: "abcd1234"
"""

RETURN = r"""
version:
  description: Information about the Semaphore server version.
  returned: success
  type: dict
  sample:
    build: "release"
    version: "2.9.48"
    update_available: false
"""

from ..module_utils.semaphore_read import get_json, read_module


def main():
    module = read_module()
    version = get_json(module, "/info")
    module.exit_json(changed=False, version=version)


if __name__ == "__main__":
    main()
