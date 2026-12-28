#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: project_environment_update
short_description: Update an existing environment in a Semaphore project
version_added: "1.0.0"
description:
  - Compare JSON by value. Supplying a secret explicitly rotates its write-only value on every run.
  - "Updates an environment in a Semaphore project."
  - "Plain variables live in C(env) (environment vars) and C(json) (extra vars)."
  - "C(extra_variables) is an alias for C(json); provide one or the other."
  - "Secrets target C(env) or C(var). Aliases C(json), C(extra_vars), C(extra_variables) map to C(var)."
  - "Existing secrets are updated by ID (or by matching name and type); new secrets are created."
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
      - "Project ID."
    type: int
    required: true
  environment_id:
    description:
      - "Environment ID to update."
    type: int
    required: true
  environment:
    description:
      - "Fields to update for the environment."
    type: dict
    required: true
    suboptions:
      name:
        description:
          - "New environment name."
        type: str
      password:
        description:
          - "Optional password (vault password)."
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
          - "List of secret items to create or update."
          - "Each secret targets either C(env) or C(var). Aliases C(json), C(extra_vars), and C(extra_variables) map to C(var)."
        type: list
        elements: dict
        suboptions:
          id:
            description:
              - "Optional secret item ID."
            type: int
          name:
            description:
              - "Secret key name."
            type: str
            required: true
          secret:
            description:
              - "Secret value."
            type: str
            required: true
          type:
            description:
              - "Target bucket for the secret."
            type: str
            required: true
            choices:
              - env
              - var
              - json
              - extra_vars
              - extra_variables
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
- name: Set an environment variable
  ebdruplab.semaphoreui.project_environment_update:
    host: https://semaphore.example.org
    port: 443
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    environment_id: 42
    environment:
      env:
        APP_ENV: production
  no_log: true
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
    manage_environment(create=False)


if __name__ == "__main__":
    main()
