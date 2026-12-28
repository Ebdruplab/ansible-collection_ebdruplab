#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: project_integration_extraction_create
short_description: Add an extracted value to a Semaphore integration
version_added: "2.0.0"
description: Create an extracted value rule for a project integration that pulls data from the request and stores it as an environment or task variable.

options:
  timeout:
    description: HTTP request timeout in seconds.
    type: int
    default: 30
  state:
    description:
      - Reuse one exact match by name within this integration. Multiple matches fail.
      - Set to C(create) for an unconditional POST.
    type: str
    choices: [present, create]
    default: present
    version_added: "5.1.0"
  host:
    description: Base URL of the Semaphore server (e.g. http://localhost).
    type: str
    required: true
  port:
    description: Port where the Semaphore API is exposed (e.g. 3000).
    type: int
    required: true
  project_id:
    description: ID of the project that owns the integration.
    type: int
    required: true
  integration_id:
    description: ID of the integration to which the extracted value will be added.
    type: int
    required: true

  extraction:
    aliases: [value]
    description: Extracted value rule to create.
    type: dict
    required: true
    suboptions:
      name:
        description: Display name of the extracted value rule.
        type: str
        required: true
      value_source:
        description: Source in the incoming request to read from.
        type: str
        default: body
        choices: [body, header, query, path]
      body_data_type:
        description: How to interpret the body when value_source is body.
        type: str
        default: json
        choices: [json, text]
      key:
        description: Key or path used to locate the value in the source.
        type: str
        required: true
      variable:
        description: Destination variable name to write to.
        type: str
        required: true
      variable_type:
        description: Destination bucket for the variable.
        type: str
        required: true
        choices: [environment, env, json, var, extra_vars, extra_variables, task]

  session_cookie:
    description: Session cookie for authentication. Use this or api_token.
    type: str
    required: false
    no_log: true
  api_token:
    description: Bearer API token for authentication. Use this or session_cookie.
    type: str
    required: false
    no_log: true
  validate_certs:
    description: Validate TLS certificates when using HTTPS.
    type: bool
    default: true

author:
  - "Kristian Ebdrup (@kris9854)"
"""

EXAMPLES = r"""
- name: Create extracted value (body -> environment var)
  ebdruplab.semaphoreui.project_integration_extraction_create:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    integration_id: 11
    extraction:
      name: "grab message"
      value_source: "body"
      body_data_type: "json"
      key: "message"
      variable: "MSG"
      variable_type: "environment"
"""

RETURN = r"""
extraction:
  description: The matching or newly created extraction rule.
  type: dict
  returned: success
status:
  description: HTTP status code from the API response.
  type: int
  returned: always
"""

from ..module_utils.semaphore_integration import manage_rule


def main():
    fields = dict(
        name=dict(type="str", required=True),
        value_source=dict(
            type="str", required=False, choices=["body", "header", "query", "path"], default="body"
        ),
        body_data_type=dict(type="str", required=False, choices=["json", "text"], default="json"),
        key=dict(type="str", required=True),
        variable=dict(type="str", required=True),
        variable_type=dict(
            type="str",
            required=True,
            choices=["environment", "env", "json", "var", "extra_vars", "extra_variables", "task"],
        ),
    )
    manage_rule("extraction", fields, create=True)


if __name__ == "__main__":
    main()
