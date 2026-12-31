#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r'''
---
module: project_inventory_get
short_description: Retrieve a specific inventory from a Semaphore project
version_added: "1.0.0"
description:
  - Fetches details of a single inventory resource within a given Semaphore project.
options:
  host:
    description:
      - Hostname or IP (including protocol) of the Semaphore server.
    type: str
    required: true
  port:
    description:
      - Port number on which the Semaphore server is listening.
    type: int
    required: true
  project_id:
    description:
      - ID of the project containing the inventory.
    type: int
    required: true
  inventory_id:
    description:
      - ID of the inventory to retrieve.
    type: int
    required: true
  session_cookie:
    description:
      - Authentication cookie returned by the login module.
    type: str
    required: false
    no_log: true
  api_token:
    description:
      - Bearer token for API authentication.
    type: str
    required: false
    no_log: true
  validate_certs:
    description:
      - Whether to validate SSL certificates.
    type: bool
    default: true
author:
  - "Kristian Ebdrup (@kris9854)"
'''

EXAMPLES = r'''
- name: Get a specific inventory
  ebdruplab.semaphoreui.project_inventory_get:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    inventory_id: 42
  register: inventory_data

- name: Dump inventory
  debug:
    var: inventory_data.inventory
'''

RETURN = r'''
inventory:
  description: Details of the requested inventory.
  type: dict
  returned: success
status:
  description: HTTP status code returned by the API.
  type: int
  returned: always
'''

from ..module_utils.semaphore_read import get_text, read_module


def main():
    module = read_module(
        project_id=dict(type="int", required=True),
        inventory_id=dict(type="int", required=True),
    )
    inventory = get_text(module, "/project/{project_id}/inventory/{inventory_id}")
    module.exit_json(changed=False, inventory=inventory, status=200)


if __name__ == "__main__":
    main()
