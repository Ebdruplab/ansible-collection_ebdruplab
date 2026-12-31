#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: project_inventory_list
short_description: List inventories for a Semaphore project
version_added: "1.0.0"
description:
  - Retrieves all inventories associated with a specific Semaphore project.
options:
  host:
    description:
      - Full host address of the Semaphore server (including http or https).
    required: true
    type: str
  port:
    description:
      - Port of the Semaphore server (e.g., 3000).
    required: true
    type: int
  project_id:
    description:
      - ID of the project whose inventories you want to list.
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
- name: List inventories for a project
  ebdruplab.semaphoreui.project_inventory_list:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
"""

RETURN = r"""
inventories:
  description: List of inventory objects associated with the project
  type: list
  returned: success
  sample:
    - id: 1
      name: Default Inventory
      type: static
"""

from ..module_utils.semaphore_read import get_json, read_module


def main():
    module = read_module(project_id=dict(type="int", required=True))
    inventories = get_json(module, "/project/{project_id}/inventory")
    module.exit_json(changed=False, inventories=inventories)


if __name__ == "__main__":
    main()
