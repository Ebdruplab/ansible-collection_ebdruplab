#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: project_integration_create
short_description: Create a Semaphore project integration
version_added: "2.0.0"
description:
  - "Creates an integration under a Semaphore project that triggers a template or workflow. Supply exactly one target."
  - "Auth methods can be provided as UI labels (e.g. C(GitHub Webhooks)) or API slugs (e.g. C(github_webhooks), C(github))."
  - "C(auth_header) applies only to C(Token) and C(HMAC); defaults to C(token) for Token and C(X-Hub-Signature-256) for HMAC if omitted."
  - "C(searchable) is always sent as C(false)."
  - "C(task_params.debug_level) is always C(4); module preserves optional C(environment) and C(params) if provided."
options:
  timeout:
    description: HTTP request timeout in seconds.
    type: int
    default: 30
  state:
    description:
      - Reuse one exact match by integration name in this project. Multiple matches fail.
      - Set to C(create) for an unconditional POST.
    type: str
    choices: [present, create]
    default: present
    version_added: "5.1.0"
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
      - "ID of the project that will own the integration."
    type: int
    required: true
  integration:
    description:
      - "Integration definition to create."
    type: dict
    required: true
    suboptions:
      name:
        description:
          - "Human-readable name for the integration."
        type: str
        required: true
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
          - "Task flags. C(debug_level) is forced to C(4) by this module; C(environment) and C(params) are preserved."
        type: dict
        suboptions:
          diff:
            description:
              - "Show diffs in task output."
            type: bool
            default: false
          dry_run:
            description:
              - "Run in check mode (no changes)."
            type: bool
            default: false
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
- name: Create integration (GitHub webhooks)
  ebdruplab.semaphoreui.project_integration_create:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 55
    integration:
      name: "Example Integration"
      template_id: 49
      auth_method: "GitHub Webhooks"   # also accepts "github" or "github_webhooks"
      auth_secret_id: 251
      task_params:
        diff: false
        dry_run: false
        environment: {}               # can be dict or JSON string
        params: {}                    # optional

- name: Create integration (Token header)
  ebdruplab.semaphoreui.project_integration_create:
    host: http://localhost
    port: 3000
    session_cookie: "{{ semaphore_session_cookie }}"
    project_id: 55
    integration:
      name: "Token-trigger"
      template_id: 49
      auth_method: "token"            # UI: "Token" also works
      auth_secret_id: 251
      auth_header: "X-Auth-Token"     # default would be "token"
"""

RETURN = r"""
integration:
  description: "Created integration object returned by the API."
  type: dict
  returned: success
status:
  description: "HTTP status code (201 or 200 on success)."
  type: int
  returned: always
"""

from ..module_utils.semaphore_integration import manage_integration


def main():
    manage_integration(create=True)


if __name__ == "__main__":
    main()
