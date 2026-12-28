#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_workflow
short_description: Manage workflows and inspect revisions
version_added: "5.0.0"
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - "List, fetch, create, update or delete records at C(/project/{project_id}/workflows)."
  - "Create reuses a matching record by default. Update writes only changed fields into the current configuration. Delete skips absent records."
  - "Requires workflow support. Updating a workflow creates a revision. Supply full arrays when replacing nodes, edges or survey variables."
  - "Required parameters by operation are listed below."
  - "For C(get), C(delete), C(revision_list) supply O(workflow_id)."
  - "For C(create) supply O(workflow)."
  - "For C(update) supply O(workflow_id), O(workflow)."
  - "For C(revision_get) supply O(workflow_id), O(revision_id)."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: "ID of the project."
    type: int
    required: true
  state:
    description:
      - For C(operation=create), reuse a single match by name. Multiple matches fail.
      - Use C(create) to explicitly request a new record each time.
    type: str
    choices: [present, create]
    default: present
    version_added: "5.1.0"
  operation:
    description: "Operation to perform."
    type: str
    required: true
    choices: ["list", "get", "create", "update", "delete", "revision_list", "revision_get"]
  workflow_id:
    description: "ID of the workflow."
    type: int
  workflow:
    description: "API fields for create or update. Supported fields include C(name), C(description), C(start_version), C(nodes), C(edges), C(survey_vars)."
    type: dict
  revision_id:
    description: "ID of the revision."
    type: int
"""

EXAMPLES = r"""
- name: Manage workflows and inspect revisions
  ebdruplab.semaphoreui.project_workflow:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    operation: list
  register: project_workflow_result

- name: Manage workflows and inspect revisions
  ebdruplab.semaphoreui.project_workflow:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    operation: create
    workflow:
      name: Release
      nodes: '{{ release_nodes }}'
      edges: '{{ release_edges }}'
  register: project_workflow_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
workflows:
  description: "Semaphore workflows."
  type: list
  returned: when the API returns this result
workflow:
  description: "Semaphore workflow."
  type: dict
  returned: when the API returns this result
revisions:
  description: "Semaphore revisions."
  type: list
  returned: when the API returns this result
revision:
  description: "Semaphore revision."
  type: dict
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            state=dict(type="str", choices=["present", "create"], default="present"),
            operation=dict(
                type="str",
                required=True,
                choices=["list", "get", "create", "update", "delete", "revision_list", "revision_get"],
            ),
            workflow_id=dict(type="int"),
            workflow=dict(type="dict"),
            revision_id=dict(type="int"),
        ),
        required_if=[
            ["operation", "get", ["workflow_id"]],
            ["operation", "delete", ["workflow_id"]],
            ["operation", "revision_list", ["workflow_id"]],
            ["operation", "create", ["workflow"]],
            ["operation", "update", ["workflow_id", "workflow"]],
            ["operation", "revision_get", ["workflow_id", "revision_id"]],
        ],
    )
    path = "/project/{project_id}/workflows/{workflow_id}/revisions"
    if api.params["operation"] == "revision_list":
        api.read(path, "revisions", list)
    elif api.params["operation"] == "revision_get":
        api.read(path + "/{revision_id}", "revision", dict)
    api.resource(
        "/project/{project_id}/workflows",
        "workflow_id",
        "workflow",
        "workflows",
        fields=["name", "description", "start_version", "nodes", "edges", "survey_vars"],
        parent_ids=["project_id"],
    )


if __name__ == "__main__":
    main()
