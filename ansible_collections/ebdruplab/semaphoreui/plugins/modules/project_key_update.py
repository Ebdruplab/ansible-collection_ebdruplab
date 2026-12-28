#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r'''
---
module: project_key_update
short_description: Update an access key in Semaphore
version_added: "2.0.2"
description:
  - Set C(override_secret=false) to manage only the name. Secret rotation always writes because the current secret is unreadable.
  - Updates an existing access key in Semaphore via C(PUT /api/project/{project_id}/keys/{key_id}).
  - Supports SSH and login/password key types and can override stored secrets.
options:
  timeout:
    description: HTTP request timeout in seconds.
    type: int
    default: 30
  host:
    description:
      - Hostname or IP of the Semaphore server (including protocol).
      - Example C(http://localhost) or C(https://semaphore.example.com).
    type: str
    required: true
  port:
    description:
      - Port of the Semaphore server, for example C(3000).
    type: int
    required: true
  project_id:
    description:
      - ID of the project containing the key.
    type: int
    required: true
  key_id:
    description:
      - ID of the access key to update.
    type: int
    required: true
  name:
    description:
      - New name of the key.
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
      - SSH key details, required for C(type=ssh) with C(override_secret=true).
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
          - Private SSH key content.
        type: str
        required: true
        no_log: true
  login_password:
    description:
      - Login/password details, required for C(type=login_password) with C(override_secret=true).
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
      - Whether to override the stored secret material.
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
- name: Update SSH key by ID (session cookie)
  ebdruplab.semaphoreui.project_key_update:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    key_id: 3
    name: "Repo Deploy Key"
    type: "ssh"
    ssh:
      login: "git"
      private_key: "{{ lookup('file', '~/.ssh/id_rsa') }}"
    override_secret: true

- name: Update login/password key by ID (API token)
  ebdruplab.semaphoreui.project_key_update:
    host: https://semaphore.example.com
    port: 443
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    key_id: 5
    name: "Docker Registry"
    type: "login_password"
    login_password:
      login: "registry-user"
      password: "{{ registry_password }}"
    override_secret: true
    validate_certs: true
'''

RETURN = r'''
changed:
  description: Whether the key was updated.
  type: bool
  returned: always
status:
  description: HTTP status code returned by the API.
  type: int
  returned: success
project_id:
  description: Project ID used in the request.
  type: int
  returned: success
key_id:
  description: Key ID that was updated.
  type: int
  returned: success
'''

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            project_id=dict(type='int', required=True),
            key_id=dict(type='int', required=True),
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
                ),
            ),
            login_password=dict(
                type='dict',
                required=False,
                no_log=True,
                options=dict(
                    login=dict(type='str', required=True),
                    password=dict(type='str', required=True, no_log=True),
                ),
            ),
            override_secret=dict(type='bool', default=True),
        ),
        sensitive=True,
    )
    p = api.params
    path = "/project/{project_id}/keys/{key_id}"
    payload = {k: p[k] for k in ("project_id", "name", "type", "override_secret")}
    payload["id"] = p["key_id"]
    ids = dict(project_id=p["project_id"], key_id=p["key_id"])
    if p["override_secret"]:
        if not p[p["type"]]:
            api.module.fail_json(msg="Supply the credential when overriding the secret.")
        payload[p["type"]] = p[p["type"]]
    else:
        current, status, _ = api.fetch(path, dict)
        if current.get("type") != p["type"]:
            api.module.fail_json(msg="Changing the key type requires a replacement secret.")
        if current.get("name") == p["name"]:
            api.module.exit_json(changed=False, status=status, **ids)
    if api.module.check_mode:
        api.module.exit_json(changed=True, check_mode=True, skipped_execution=True, **ids)
    _, status, _ = api.call("PUT", path, body=payload)
    api.module.exit_json(changed=True, status=status, **ids)


if __name__ == "__main__":
    main()
