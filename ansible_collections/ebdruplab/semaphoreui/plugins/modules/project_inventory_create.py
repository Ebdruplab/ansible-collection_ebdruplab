#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

from ..module_utils.semaphore_resources import create_api, create_if_missing

DOCUMENTATION = r'''
---
module: project_inventory_create
short_description: Create an inventory in Semaphore
version_added: "1.0.0"
description:
  - Creates an inventory inside a Semaphore project.
  - Supports static text, static YAML, or file-based inventory from a repository.
options:
  state:
    description:
      - C(present) creates only when there is no exact name match in this project.
      - Returns one existing match unchanged. Multiple matches fail.
      - C(create) always requests a new inventory, even if the name already exists.
    type: str
    choices: [present, create]
    default: present
  timeout:
    description: Socket timeout in seconds.
    type: int
    default: 30
  host:
    description:
      - Hostname or IP of the Semaphore server (with protocol).
    type: str
    required: true
  port:
    description:
      - Port of the Semaphore server (e.g., 3000).
    type: int
    required: true
  project_id:
    description:
      - ID of the Semaphore project.
    type: int
    required: true
  inventory:
    description:
      - Dictionary describing the inventory.
      - Must include ssh_key_id (user credentials) and may include become_key_id (sudo credentials).
      - For type 'file', include repository_id and inventory_file (or inventory path).
    type: dict
    required: true
    suboptions:
      name:
        description: Name of the inventory. Required for C(state=present).
        type: str
      type:
        description: Inventory type.
        type: str
        choices: [static, static-yaml, file]
        required: true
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
        required: true
        version_added: 2.0.0
      become_key_id:
        description: Become (sudo) key to use.
        type: int
        version_added: 2.0.0
  session_cookie:
    description:
      - Session cookie used for authentication.
    type: str
    required: false
    no_log: true
  api_token:
    description:
      - API token used for authentication.
    type: str
    required: false
    no_log: true
  validate_certs:
    description:
      - Whether to validate TLS certificates.
    type: bool
    default: true
author:
  - "Kristian Ebdrup (@kris9854)"
'''

EXAMPLES = r'''
- name: Create static inventory
  ebdruplab.semaphoreui.project_inventory_create:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    state: present
    inventory:
      name: "Local Static Inventory"
      type: "static"
      inventory: "localhost ansible_connection=local"
      ssh_key_id: 42
      become_key_id: 7

- name: Create YAML static inventory (no become)
  ebdruplab.semaphoreui.project_inventory_create:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    inventory:
      name: "Static YAML Inventory"
      type: "static-yaml"
      inventory: |
        all:
          hosts:
            localhost:
              ansible_connection: local
      ssh_key_id: 42

- name: Create repository file-based inventory
  ebdruplab.semaphoreui.project_inventory_create:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    inventory:
      name: "Git Inventory"
      type: "file"
      repository_id: 12
      inventory_file: "inventories/production.ini"
      ssh_key_id: 42
      become_key_id: 7
'''

RETURN = r'''
inventory:
  description: The created or existing inventory.
  type: dict
  returned: success
'''

def main():
    api = create_api(
        inventory=dict(
            type='dict',
            required=True,
            options=dict(
                name=dict(type='str', required=False),
                type=dict(type='str', required=True, choices=['static', 'static-yaml', 'file']),
                inventory=dict(type='str', required=False),
                inventory_file=dict(type='str', required=False),
                repository_id=dict(type='int', required=False),
                ssh_key_id=dict(type='int', required=True),
                become_key_id=dict(type='int', required=False),
            ),
        ),
    )
    payload = {k: v for k, v in api.params["inventory"].items() if v is not None}
    payload["project_id"] = api.params["project_id"]
    kind = payload["type"]
    filename = payload.pop("inventory_file", None)
    if kind == "file":
        if filename:
            payload["inventory"] = filename
        if not payload.get("repository_id") or not payload.get("inventory"):
            api.module.fail_json(msg="File inventories require repository_id and an inventory path.")
    elif "inventory" not in payload:
        api.module.fail_json(msg="Static inventories require inventory content.")
    payload["inventory_mode"] = {"static": "text", "static-yaml": "yaml", "file": "file"}[kind]
    result, status = create_if_missing(api, "inventory", payload)
    api.module.exit_json(changed=True, status=status, inventory=result)


if __name__ == "__main__":
    main()
