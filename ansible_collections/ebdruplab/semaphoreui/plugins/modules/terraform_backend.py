#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: terraform_backend
short_description: Lock, update or unlock a Semaphore Terraform HTTP backend
version_added: "5.1.0"
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - For maintenance of a backend alias using its HTTP Basic access key. Use HTTPS and C(no_log=true).
  - Acquire a unique lock before updating, and release it in an always block after a successful lock.
  - The caller owns the lock lifecycle. Lock conflicts fail. Lock and unlock are explicit actions.
  - Update reads the current state and skips an identical snapshot. It rejects a different lineage or a non-increasing serial.
  - Check mode reads only for updates and never acquires or releases a lock.
  - Never run concurrently with Terraform against the same state. Back up the state before changing it.
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
options:
  alias:
    description: Backend alias from M(ebdruplab.semaphoreui.project_terraform_alias).
    type: str
    required: true
  username:
    description: Backend access key login.
    type: str
    required: true
  password:
    description: Backend access key password.
    type: str
    required: true
  operation:
    description: HTTP backend operation.
    type: str
    choices: [lock, update, unlock]
    required: true
  lock_info:
    description: Terraform lock information including the unique string C(ID). Use the same ID for all three operations.
    type: dict
    required: true
  snapshot:
    description: Complete Terraform state document including version, serial, lineage and resources. Required for updates.
    type: dict
"""

EXAMPLES = r"""
- name: Publish a prepared Terraform snapshot under a lock
  no_log: true
  module_defaults:
    ebdruplab.semaphoreui.terraform_backend:
      host: https://semaphore.example.org
      port: 443
      alias: "{{ backend_alias }}"
      username: "{{ backend_username }}"
      password: "{{ backend_password }}"
      lock_info: "{{ unique_lock_info }}"
  block:
    - name: Acquire the backend lock
      ebdruplab.semaphoreui.terraform_backend:
        operation: lock
      register: acquired

    - name: Save the newer snapshot
      ebdruplab.semaphoreui.terraform_backend:
        operation: update
        snapshot: "{{ prepared_state }}"
  always:
    - name: Release the lock
      ebdruplab.semaphoreui.terraform_backend:
        operation: unlock
      when: acquired is succeeded and acquired is changed

- name: Preview a state update
  ebdruplab.semaphoreui.terraform_backend:
    host: https://semaphore.example.org
    port: 443
    alias: "{{ backend_alias }}"
    username: "{{ backend_username }}"
    password: "{{ backend_password }}"
    lock_info: "{{ unique_lock_info }}"
    operation: update
    snapshot: "{{ prepared_state }}"
  check_mode: true
  no_log: true
"""

RETURN = r"""
status:
  description: HTTP status of the last request. Ansible may mask numbers matching protected snapshot values.
  type: int
  returned: after an HTTP request
changed:
  description: Whether the action ran or the snapshot differs.
  type: bool
  returned: success
"""

import json

from ..module_utils.semaphore_endpoint import endpoint_path
from ..module_utils.semaphore_terraform import backend_client, validate_state


def main():
    api, headers = backend_client(
        operation=dict(type="str", required=True, choices=["lock", "update", "unlock"]),
        lock_info=dict(type="dict", required=True, no_log=True),
        snapshot=dict(type="dict", no_log=True),
    )
    p = api.params
    path = "/terraform/{alias}"
    try:
        endpoint_path(path, p)
    except ValueError as exc:
        api.module.fail_json(msg=str(exc))
    lock_id = p["lock_info"].get("ID")
    if not isinstance(lock_id, str) or not lock_id.strip():
        api.module.fail_json(msg="Supply a non-empty lock_info.ID.")
    op = p["operation"]
    body = p["lock_info"]
    method = op.upper()
    query = None
    if op == "update":
        method = "POST"
        body = p["snapshot"]
        validate_state(api, body)
        if (
            not isinstance(body.get("lineage"), str)
            or not body["lineage"].strip()
            or not isinstance(body.get("resources"), list)
        ):
            api.module.fail_json(msg="Supply a complete snapshot with a lineage and resources.")
        current, status, _ = api.call("GET", path, headers=headers, allow_not_found=True)
        if status not in (204, 404):
            if status != 200:
                api.module.fail_json(msg="Incomplete backend response.", status=status)
            validate_state(api, current)
            # Only equal serials in the same lineage can be identical. Keep JSON
            # comparisons type-sensitive (e.g. true and 1 are distinct in state).
            same_lineage = current.get("lineage") == body["lineage"]
            if same_lineage and current["serial"] == body["serial"]:
                if json.dumps(body, sort_keys=True) == json.dumps(current, sort_keys=True):
                    api.module.exit_json(changed=False, status=status)
            if not same_lineage or current["serial"] >= body["serial"]:
                api.module.fail_json(
                    msg="Refusing to overwrite a different lineage or an equal or newer serial."
                )
        query = {"ID": lock_id}
    elif p["snapshot"] is not None:
        api.module.fail_json(msg="Supply snapshot only for operation=update.")
    if api.module.check_mode:
        api.module.exit_json(changed=True, check_mode=True, skipped_execution=True)
    _, status, _ = api.call(method, path, headers=headers, query=query, body=body, text=True)
    api.module.exit_json(changed=True, status=status)


if __name__ == "__main__":
    main()
