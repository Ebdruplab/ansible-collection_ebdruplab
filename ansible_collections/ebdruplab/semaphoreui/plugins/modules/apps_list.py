#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: apps_list
short_description: Get list of apps from Semaphore
version_added: "1.0.0"
description:
  - Retrieves all apps defined in a Semaphore instance.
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
- name: Get list of apps from Semaphore
  ebdruplab.semaphoreui.apps_list:
    host: http://localhost
    port: 3000
    session_cookie: "{{ session_cookie }}"
  register: result

- name: Show app names
  debug:
    var: result.apps
"""

RETURN = r"""
apps:
  description: A list of app objects retrieved from Semaphore.
  type: list
  returned: success
  sample:
    - id: 1
      name: my-app
      git_url: https://github.com/example/repo.git
"""

from ..module_utils.semaphore_read import get_text, read_module


def main():
    module = read_module()
    apps = get_text(module, "/apps")
    module.exit_json(changed=False, apps=apps)


if __name__ == "__main__":
    main()
