#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: project_environment_create
short_description: Create a Semaphore environment
version_added: "1.0.0"
description:
  - Compare JSON by value. Reuse secrets with the same name and type. Use the update module to rotate them.
  - "Creates an environment inside a Semaphore project."
  - "Supports two buckets for plain variables: environment variables (C(env)) and extra variables (C(json))."
  - "C(extra_variables) is an alias for C(json) (provide one or the other)."
  - "Secrets target a bucket using C(type). Use C(env) for environment variables or C(var) for extra variables (aliases: C(json), C(extra_vars), C(extra_variables))."
  - "Secret operation is C(create) when an environment is created. Use C(project_environment_update) to manage existing secrets."
options:
  timeout:
    description: HTTP request timeout in seconds.
    type: int
    default: 30
  host:
    description:
      - "Base URL (scheme + host) of the Semaphore server, e.g. C(http://localhost)."
    type: str
    required: true
  port:
    description:
      - "Port where the Semaphore API is exposed, e.g. C(3000)."
    type: int
    required: true
  project_id:
    description:
      - "ID of the project where the environment will be created."
    type: int
    required: true
  environment:
    description:
      - "Environment definition to create."
    type: dict
    required: true
    suboptions:
      name:
        description:
          - "Human-readable name of the environment."
        type: str
        required: true
      password:
        description:
          - "Optional password (vault password). Marked C(no_log) in the module args."
        type: str
      env:
        description:
          - "Environment variables. Accepts a dict or a valid JSON string."
        type: raw
      json:
        description:
          - "Extra variables. Accepts a dict or a valid JSON string."
        type: raw
      extra_variables:
        description:
          - "Alias of C(json). Provide either C(json) or C(extra_variables), not both."
        type: raw
      secrets:
        description:
          - "List of secret items to create. Each secret targets either the environment bucket (C(env)) or the extra vars bucket (C(var)/aliases)."
        type: list
        elements: dict
        suboptions:
          id:
            description:
              - "Optional ID for the secret item. If omitted, a default is used."
            type: int
          name:
            description:
              - "Secret key name as it will appear in the chosen bucket."
            type: str
            required: true
          secret:
            description:
              - "Secret value. Marked C(no_log) in the module args."
            type: str
            required: true
          type:
            description:
              - "Target bucket for the secret."
              - "Use C(env) for environment variables or C(var) for extra variables. Aliases C(json), C(extra_vars), and C(extra_variables) also map to C(var)."
            type: str
            required: true
            choices:
              - env
              - var
              - json
              - extra_vars
              - extra_variables
  state:
    description:
      - Desired state of the named environment.
      - C(present) looks up an existing environment and updates it instead of creating a duplicate.
      - C(create) always creates a new environment.
    type: str
    choices: [present, create]
    default: present
  lookup_name:
    description:
      - Existing environment name used for lookup when C(state=present).
      - Set this when renaming an environment; C(environment.name) becomes the new name.
    type: str
    required: false
  id:
    description:
      - Existing environment ID to manage when C(state=present).
      - When supplied, this takes precedence over name lookup and permits a safe rename.
    type: int
    required: false
  session_cookie:
    description:
      - "Session cookie for authentication. Use this or C(api_token)."
    type: str
    required: false
    no_log: true
  api_token:
    description:
      - "API token for authentication. Use this or C(session_cookie)."
    type: str
    required: false
    no_log: true
  validate_certs:
    description:
      - "Whether to validate TLS certificates when using HTTPS."
    type: bool
    default: true
author:
  - "Kristian Ebdrup (@kris9854)"
"""

EXAMPLES = r"""
- name: Ensure an environment exists without creating a duplicate
  ebdruplab.semaphoreui.project_environment_create:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    state: present
    environment:
      name: Production
      env:
        APP_ENV: production

- name: Rename an environment in place
  ebdruplab.semaphoreui.project_environment_create:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    state: present
    id: 42
    environment:
      name: Production EU
"""

RETURN = r"""
environment:
  description: Existing or saved environment. Protect sensitive values with C(no_log=true).
  type: dict
  returned: success outside check mode
status:
  description: HTTP status code.
  type: int
  returned: success outside check mode
before:
  description: Original values for the requested fields with secrets masked.
  type: dict
  returned: when previewing an update in check mode
after:
  description: Planned values for the requested fields with secrets masked.
  type: dict
  returned: when previewing an update in check mode
"""

from ..module_utils.semaphore_environment import manage_environment


def main():
    manage_environment(create=True)


if __name__ == "__main__":
    main()
