#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

from ..module_utils.semaphore_resources import create_api, create_if_missing

DOCUMENTATION = r'''
---
module: project_key_create
short_description: Create an access key in Semaphore
version_added: "1.0.0"
description:
  - Creates a new access key in Semaphore, supporting SSH or login/password types.
options:
  state:
    description:
      - C(present) creates only when there is no exact name match in this project.
      - Returns one existing match unchanged. Multiple matches fail.
      - C(create) always requests a new key, even if the name already exists.
    type: str
    choices: [present, create]
    default: present
  timeout:
    description: Socket timeout in seconds.
    type: int
    default: 30
  host:
    description:
      - Semaphore server URL including the scheme and excluding the port.
    type: str
    required: true
  port:
    description:
      - Port of the Semaphore server (e.g., 3000).
    type: int
    required: true
  project_id:
    description:
      - ID of the project to create the key in.
    type: int
    required: true
  name:
    description:
      - Name of the key.
    type: str
    required: true
  type:
    description:
      - Type of the access key.
    type: str
    choices: ["ssh", "login_password"]
    required: true
  ssh:
    description:
      - SSH key details (required if type is C(ssh)).
    type: dict
    required: false
    no_log: true
    suboptions:
      login:
        description:
          - SSH login username.
        type: str
        required: true
      passphrase:
        description:
          - Optional SSH key passphrase.
        type: str
        required: false
        no_log: true
      private_key:
        description:
          - The private SSH key content.
        type: str
        required: true
        no_log: true
  login_password:
    description:
      - Login/password details (required if type is C(login_password)).
    type: dict
    required: false
    no_log: true
    suboptions:
      login:
        description:
          - Login username.
        type: str
        required: true
      password:
        description:
          - Login password.
        type: str
        required: true
        no_log: true
  override_secret:
    description:
      - Set the override flag on creation. Existing keys are never rotated by this module.
    type: bool
    default: true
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
      - Whether to validate TLS certificates.
    type: bool
    default: true
author:
  - "Kristian Ebdrup (@kris9854)"
'''

EXAMPLES = r'''
- name: Create an SSH key
  ebdruplab.semaphoreui.project_key_create:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    state: present
    name: "SSH Key"
    type: "ssh"
    ssh:
      login: "git"
      private_key: "{{ lookup('file', '~/.ssh/id_rsa') }}"

- name: Create a login/password key
  ebdruplab.semaphoreui.project_key_create:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    name: "Basic Auth"
    type: "login_password"
    login_password:
      login: "admin"
      password: "{{ semaphore_key_password }}"
'''

RETURN = r'''
key:
  description:
    - Metadata of the created or existing key. Credentials are excluded.
  type: dict
  returned: success
'''

def main():
    api = create_api(
        name=dict(type='str', required=True),
        type=dict(type='str', required=True, choices=["ssh", "login_password"]),
        ssh=dict(
            type='dict',
            required=False,
            no_log=True,
            options=dict(
                login=dict(type='str', required=True),
                passphrase=dict(type='str', required=False, no_log=True),
                private_key=dict(type='str', required=True, no_log=True),
            )
        ),
        login_password=dict(
            type='dict',
            required=False,
            no_log=True,
            options=dict(
                login=dict(type='str', required=True),
                password=dict(type='str', required=True, no_log=True),
            )
        ),
        override_secret=dict(type='bool', default=True),
    )
    p = api.params
    key_type = p["type"]
    if not p.get(key_type):
        api.module.fail_json(msg=f"Provide {key_type} credentials for this key type.")
    payload = {key: p[key] for key in ("name", "type", "project_id", "override_secret", key_type)}
    key, status = create_if_missing(api, "key", payload)
    api.module.exit_json(changed=True, status=status, key=key)


if __name__ == "__main__":
    main()
