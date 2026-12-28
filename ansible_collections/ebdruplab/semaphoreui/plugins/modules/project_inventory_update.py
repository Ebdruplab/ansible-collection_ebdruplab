#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r'''
---
module: project_inventory_update
short_description: Update an inventory in Semaphore
version_added: "1.0.0"
description:
  - Preserve omitted fields and write only when the requested settings differ.
  - Updates an existing inventory inside a Semaphore project.
options:
  timeout:
    description: HTTP request timeout in seconds.
    type: int
    default: 30
  host:
    description:
      - Hostname of the Semaphore server (including http/https).
    type: str
    required: true
  port:
    description:
      - Port on which the Semaphore API is running.
    type: int
    required: true
  project_id:
    description:
      - ID of the project containing the inventory.
    type: int
    required: true
  inventory_id:
    description:
      - ID of the inventory to update.
    type: int
    required: true
  inventory:
    description:
      - Dictionary containing the updated inventory fields.
      - May include ssh_key_id (user credentials) and become_key_id (sudo credentials).
      - For type 'file', include repository_id and inventory_file (or inventory path).
    type: dict
    required: true
    suboptions:
      name:
        description: Name of the inventory.
        type: str
      type:
        description: Inventory type.
        type: str
        choices: [static, static-yaml, file]
      inventory:
        description: For static/static-yaml, the content. For file, the file path.
        type: str
      inventory_file:
        description: Alias for file path when type is 'file'.
        type: str
      repository_id:
        description: Repository ID when type is 'file'.
        type: int
      ssh_key_id:
        description: SSH key (user credentials) to use.
        type: int
        version_added: 2.0.0
      become_key_id:
        description: Become (sudo) key to use.
        type: int
        version_added: 2.0.0
  session_cookie:
    description:
      - Session cookie for authentication.
    type: str
    required: false
    no_log: true
  api_token:
    description:
      - Bearer token for authentication.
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
- name: Update an inventory (change name and attach creds)
  ebdruplab.semaphoreui.project_inventory_update:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    inventory_id: 2
    inventory:
      name: "Updated Inventory"
      ssh_key_id: 42
      become_key_id: 7
'''

RETURN = r'''
inventory:
  description: The updated inventory object (if returned by the API, or the payload for 204 responses).
  type: dict
  returned: success
status:
  description: HTTP response code returned by the API.
  type: int
  returned: always
'''

from ..module_utils.semaphore_endpoint import Semaphore
from ..module_utils.semaphore_resources import update_resource


def main():
    api = Semaphore(
        dict(
            project_id=dict(type='int', required=True),
            inventory_id=dict(type='int', required=True),
            inventory=dict(
                type='dict',
                required=True,
                options=dict(
                    name=dict(type='str', required=False),
                    type=dict(type='str', required=False, choices=['static', 'static-yaml', 'file']),
                    inventory=dict(type='str', required=False),
                    inventory_file=dict(type='str', required=False),
                    repository_id=dict(type='int', required=False),
                    ssh_key_id=dict(type='int', required=False),
                    become_key_id=dict(type='int', required=False),
                ),
            ),
        ),
        sensitive=True,
    )
    desired = {key: value for key, value in api.params["inventory"].items() if value is not None}
    fields = (
        "name",
        "inventory",
        "type",
        "repository_id",
        "ssh_key_id",
        "become_key_id",
        "runner_tag",
        "template_id",
    )
    update_resource(api, "inventory", desired, fields, required=("name", "type"))


if __name__ == "__main__":
    main()
