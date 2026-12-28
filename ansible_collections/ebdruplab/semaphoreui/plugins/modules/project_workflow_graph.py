#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_workflow_graph
short_description: Inspect workflow dependencies and detect cycles
version_added: "5.1.0"
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - "Requires Semaphore workflow support."
  - "Computes dependency layers for the current graph using all edges, including conditional branches. This is a structural report. Actual execution also depends on branch conditions and node convergence rules."
  - "Notes are excluded. Edges with missing endpoints and duplicate node IDs fail validation. Nodes blocked by cycles include their downstream dependents."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: ID of the project.
    type: int
    required: true
  workflow_id:
    description: ID of the workflow.
    type: int
    required: true
"""

EXAMPLES = r"""
- name: "Inspect workflow dependencies and detect cycles"
  ebdruplab.semaphoreui.project_workflow_graph:
    host: https://semaphore.example.org
    port: 443
    api_token: "{{ semaphore_api_token }}"
    project_id: 7
    workflow_id: 3
  register: report
"""

RETURN = r"""
status:
  description: HTTP status of the last successful request.
  type: int
  returned: success
has_cycle:
  description: Whether the graph contains a directed cycle.
  type: bool
  returned: success
layers:
  description: Topological layers containing node_ids in ascending order.
  type: list
  elements: dict
  returned: success
blocked_node_ids:
  description: IDs in cycles or downstream of them.
  type: list
  elements: int
  returned: success
root_node_ids:
  description: Node IDs with no incoming edges.
  type: list
  elements: int
  returned: success
leaf_node_ids:
  description: Node IDs with no outgoing edges.
  type: list
  elements: int
  returned: success
template_ids:
  description: Unique task template IDs referenced by the graph.
  type: list
  elements: int
  returned: success
"""

from ..module_utils.semaphore_reports import WORKFLOW, valid_id, workflow_api


def main():
    api = workflow_api()
    graph, status, _ = api.fetch(WORKFLOW, dict)
    if graph.get("id") != api.params["workflow_id"] or not valid_id(graph.get("id")):
        api.module.fail_json(msg="Unexpected workflow ID.")
    if any(
        key not in graph or (graph[key] is not None and not isinstance(graph[key], list))
        for key in ("nodes", "edges")
    ):
        api.module.fail_json(msg="Expected workflow nodes and edges.")
    successors = {}
    seen = set()
    templates = set()
    for node in graph["nodes"] or []:
        node_id = node.get("id") if isinstance(node, dict) else None
        if not valid_id(node_id) or node_id in seen:
            api.module.fail_json(msg="Invalid or duplicate node ID.")
        seen.add(node_id)
        if node.get("kind") == "note":
            continue
        successors[node_id] = set()
        if valid_id(node.get("template_id")):
            templates.add(node["template_id"])

    incoming = dict.fromkeys(successors, 0)
    for edge in graph["edges"] or []:
        if not isinstance(edge, dict):
            api.module.fail_json(msg="Invalid workflow edge.")
        src, dst = edge.get("source_node_id"), edge.get("destination_node_id")
        if not valid_id(src) or not valid_id(dst) or src not in successors or dst not in successors:
            api.module.fail_json(msg="Workflow edge references a missing or non-executable node.")
        if dst not in successors[src]:
            successors[src].add(dst)
            incoming[dst] += 1

    roots = sorted(key for key, count in incoming.items() if not count)
    ready = roots
    layers = []
    while ready:
        layers.append({"node_ids": ready})
        following = []
        for key in ready:
            for dst in successors[key]:
                incoming[dst] -= 1
                if not incoming[dst]:
                    following.append(dst)
        ready = sorted(following)
    blocked = sorted(key for key, count in incoming.items() if count)
    api.module.exit_json(
        changed=False,
        status=status,
        root_node_ids=roots,
        layers=layers,
        leaf_node_ids=sorted(key for key, children in successors.items() if not children),
        blocked_node_ids=blocked,
        has_cycle=bool(blocked),
        template_ids=sorted(templates),
    )


if __name__ == "__main__":
    main()
