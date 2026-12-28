#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: project_integration_update
short_description: Update a Semaphore project integration
version_added: "2.0.0"
description:
  - Read the current configuration, preserve omitted fields and skip unchanged writes.
  - Updates an existing integration under a Semaphore project.
  - Changing the target replaces the previous template or workflow. Omitted task parameters are preserved.
options:
  timeout:
    description: HTTP request timeout in seconds.
    type: int
    default: 30
  host:
    description:
      - Base URL of the Semaphore server including scheme, e.g. C(http://localhost).
    type: str
    required: true
  port:
    description:
      - Port where the Semaphore API is exposed, e.g. C(3000).
    type: int
    required: true
  project_id:
    description:
      - ID of the project that owns the integration.
    type: int
    required: true
  integration_id:
    description:
      - ID of the integration to update.
    type: int
    required: true
  integration:
    description:
      - Fields to update on the integration.
    type: dict
    required: true
    suboptions:
      name:
        description:
          - New human-readable name for the integration.
        type: str
      template_id:
        description: Task template to trigger. Mutually exclusive with C(workflow_id).
        type: int
      workflow_id:
        description: Workflow to trigger on a workflow-enabled server.
        type: int
        version_added: "5.0.0"
      auth_method:
        description:
          - "Authentication method to use (UI label or API slug)."
        type: str
        choices:
          - "None"
          - "GitHub Webhooks"
          - "Bitbucket Webhooks"
          - "Token"
          - "HMAC"
          - "BasicAuth"
          - "none"
          - "github"
          - "github_webhooks"
          - "bitbucket"
          - "bitbucket_webhooks"
          - "token"
          - "hmac"
          - "basic"
      auth_header:
        description:
          - "HTTP header that carries the auth secret. Only used for C(Token) and C(HMAC)."
        type: str
      auth_secret_id:
        description:
          - "ID of the secret used by the selected auth method."
        type: int
      task_params:
        description:
          - "Task overrides to merge into the existing template settings."
        type: dict
        suboptions:
          diff:
            description:
              - "Show diffs in task output."
            type: bool
          dry_run:
            description:
              - "Run in check mode (no changes)."
            type: bool
          environment:
            description:
              - "JSON string or object passed to the task environment. Dicts/lists are JSON-encoded automatically."
            type: raw
          params:
            description:
              - "Arbitrary parameters object passed to the task."
            type: dict
  session_cookie:
    description:
      - Session cookie for authentication. Use this or C(api_token).
    type: str
    required: false
    no_log: true
  api_token:
    description:
      - API token for authentication. Use this or C(session_cookie).
    type: str
    required: false
    no_log: true
  validate_certs:
    description:
      - Validate TLS certificates when using HTTPS.
    type: bool
    default: true
author:
  - "Kristian Ebdrup (@kris9854)"
"""

EXAMPLES = r"""
- name: Update integration (switch to Token auth and enable diff)
  ebdruplab.semaphoreui.project_integration_update:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 226
    integration_id: 1
    integration:
      name: "Example Integration name"
      template_id: 1
      auth_method: "Token"
      auth_header: "token"   # only for Token/HMAC; defaults to "token"
      auth_secret_id: 3
      task_params:
        diff: true
        dry_run: false
"""

RETURN = r"""
integration:
  description:
    - Server response (if any). When the API returns 204, this contains the payload sent.
  type: dict
  returned: success
status:
  description:
    - HTTP status code (204 or 200 on success).
  type: int
  returned: always
"""

from ..module_utils.semaphore_integration import manage_integration


def main():
    manage_integration(create=False)


if __name__ == "__main__":
    main()
