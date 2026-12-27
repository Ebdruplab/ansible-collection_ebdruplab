#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: user_totp
short_description: Manage a user's time-based one-time password enrollment
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - Enable TOTP, retrieve the authenticator QR image or disable a specific enrollment.
  - Requires TOTP support on the server and permission to manage the account.
  - Enabling an existing enrollment keeps the original authenticator and returns its ID.
  - Store any recovery code securely on first enrollment. Semaphore returns it only once.
  - Use C(no_log=true) for this module and any task that handles the QR image or recovery code.
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  user_id:
    description: ID of the account to manage.
    type: int
    required: true
  operation:
    description:
      - V(enable) creates an enrollment if needed.
      - V(qr) retrieves the PNG containing the authenticator secret.
      - V(disable) removes the specified enrollment if present.
    type: str
    choices: [enable, qr, disable]
    required: true
  totp_id:
    description: Enrollment ID returned by V(enable). Required for V(qr) and V(disable).
    type: int
"""

EXAMPLES = r"""
- name: Enroll an account and register any new recovery code
  ebdruplab.semaphoreui.user_totp:
    host: https://semaphore.example.org
    port: 443
    session_cookie: "{{ login_result.session_cookie }}"
    user_id: 7
    operation: enable
  register: enrollment
  no_log: true

- name: Fetch the authenticator QR image for the enrolled account
  ebdruplab.semaphoreui.user_totp:
    host: https://semaphore.example.org
    port: 443
    session_cookie: "{{ login_result.session_cookie }}"
    user_id: 7
    operation: qr
    totp_id: "{{ enrollment.totp_id }}"
  when: enrollment.totp_id is defined
  register: authenticator
  no_log: true
"""

RETURN = r"""
status:
  description: HTTP status of the last request.
  type: int
  returned: success
totp_id:
  description: ID of the active enrollment.
  type: int
  returned: when the enrollment exists after enabling or reading it
recovery_code:
  description: Private one-time recovery code. Store it in a secret manager.
  type: str
  returned: only on creation when recovery is enabled
qr_png_base64:
  description: Base64-encoded PNG containing the private enrollment secret.
  type: str
  returned: for V(qr)
"""

from base64 import b64encode

from ..module_utils.semaphore_endpoint import Semaphore


def enrollment_id(api, enrollment):
    if (
        not isinstance(enrollment, dict)
        or not isinstance(enrollment.get("id"), int)
        or enrollment["id"] <= 0
        or enrollment.get("user_id") != api.params["user_id"]
    ):
        api.module.fail_json(msg="Semaphore returned an invalid TOTP enrollment.")
    return enrollment["id"]


def main():
    api = Semaphore(
        {
            "user_id": {"type": "int", "required": True},
            "operation": {"type": "str", "required": True, "choices": ["enable", "qr", "disable"]},
            "totp_id": {"type": "int"},
        },
        required_if=[["operation", "qr", ["totp_id"]], ["operation", "disable", ["totp_id"]]],
        sensitive=True,
    )
    op = api.params["operation"]
    totp_id = api.params["totp_id"]
    if api.params["user_id"] <= 0 or (totp_id is not None and totp_id <= 0):
        api.module.fail_json(msg="User and enrollment IDs must be positive.")
    if op == "enable" and totp_id is not None:
        api.module.fail_json(msg="Omit totp_id when enabling TOTP.")

    user, status, _ = api.fetch("/users/{user_id}", dict)
    if user.get("id") != api.params["user_id"] or not user.get("email"):
        api.module.fail_json(msg="Could not read the full account. Check the user ID and permissions.")
    current = enrollment_id(api, user["totp"]) if user.get("totp") is not None else None
    path = "/users/{user_id}/2fas/totp"
    if current is not None and op == "enable":
        api.module.exit_json(changed=False, status=status, totp_id=current)
    if current is None and op == "disable":
        api.module.exit_json(changed=False, status=status)
    # The server may return the current QR image even when given an obsolete ID.
    if current != totp_id:
        api.module.fail_json(msg="The requested TOTP enrollment is not active on this account.")
    if op == "qr":
        image, status, _ = api.call("GET", path + "/{totp_id}/qr", binary=True)
        if not image.startswith(b"\x89PNG\r\n\x1a\n"):
            api.module.fail_json(msg="Semaphore did not return a PNG image.", status=status)
        api.module.exit_json(
            changed=False, status=status, totp_id=current, qr_png_base64=b64encode(image).decode("ascii")
        )

    if api.module.check_mode:
        api.module.exit_json(changed=True, status=status, check_mode=True, skipped_execution=True)
    if op == "disable":
        _, status, _ = api.call("DELETE", path + "/{totp_id}")
        api.module.exit_json(changed=True, status=status)

    created, status, _ = api.call("POST", path)
    result = {"totp_id": enrollment_id(api, created)}
    if created.get("recovery_code"):
        result["recovery_code"] = created["recovery_code"]
    api.module.exit_json(changed=True, status=status, **result)


if __name__ == "__main__":
    main()
