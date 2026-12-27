#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: user_ldap_link
short_description: Link an LDAP identity to the authenticated Semaphore account
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - Requires a configured LDAP provider and a server with external identity linking.
  - The token or session selects the Semaphore account. Supply that account owner's LDAP credentials.
  - Semaphore verifies ownership on each run and rejects conflicting links. Repeating the same link reports no change.
  - Check mode inspects the provider's existing link without submitting LDAP credentials.
  - Use M(ebdruplab.semaphoreui.user_identity) to list or unlink identities.
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  username:
    description: Username on the LDAP provider.
    type: str
    required: true
  password:
    description: LDAP password used to confirm account ownership.
    type: str
    required: true
  provider:
    description: LDAP provider ID configured in Semaphore.
    type: str
    default: ldap
"""

EXAMPLES = r"""
- name: Link my corporate directory identity
  ebdruplab.semaphoreui.user_ldap_link:
    host: https://semaphore.example.org
    port: 443
    session_cookie: "{{ login_result.session_cookie }}"
    username: "{{ ldap_username }}"
    password: "{{ vault_ldap_password }}"
    provider: corporate
  no_log: true
"""

RETURN = r"""
status:
  description: HTTP status of the last request.
  type: int
  returned: success
user_id:
  description: ID of the authenticated Semaphore account.
  type: int
  returned: success
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        {
            "username": {"type": "str", "required": True},
            "password": {"type": "str", "required": True, "no_log": True},
            "provider": {"type": "str", "default": "ldap"},
        },
        sensitive=True,
    )
    p = api.params
    if not p["username"].strip() or not p["password"] or not p["provider"].strip():
        api.module.fail_json(msg="Provide a non-empty LDAP username, password and provider.")
    user, _, _ = api.fetch("/user", dict)
    user_id = user.get("id")
    if not isinstance(user_id, int) or user_id <= 0:
        api.module.fail_json(msg="Missing account ID in the Semaphore profile.")
    identities, status, _ = api.fetch(f"/users/{user_id}/identities", list)
    if any(not isinstance(item, dict) for item in identities):
        api.module.fail_json(msg="Semaphore returned an invalid identity list.", status=status)
    linked = any(item.get("type") == "ldap" and item.get("provider") == p["provider"] for item in identities)
    if api.module.check_mode:
        api.module.exit_json(
            changed=not linked, status=status, user_id=user_id, check_mode=True, skipped_execution=True
        )
    # The list contains an LDAP distinguished name, which cannot be compared to
    # a login name locally. Let Semaphore validate the identity even on repeats.
    body = {key: p[key] for key in ("username", "password", "provider")}
    _, status, _ = api.call("POST", "/user/identities/ldap", body=body)
    api.module.exit_json(changed=not linked, user_id=user_id, status=status)


if __name__ == "__main__":
    main()
