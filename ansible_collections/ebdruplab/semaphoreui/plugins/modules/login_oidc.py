#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: login_oidc
short_description: Start an OpenID Connect login or submit its callback to Semaphore
version_added: "5.1.0"
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - Start a sign-in with the configured provider and return the authorization URL and state cookie.
  - The caller handles the interactive provider step. Use C(redirect) only for an unconsumed callback from that flow.
  - Contact only Semaphore. Redirects are returned without following them.
  - Use HTTPS and C(no_log=true). Check mode skips both operations, including GET requests.
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
options:
  operation:
    description: Start a login or complete its callback.
    type: str
    choices: [login, redirect]
    default: login
  provider:
    description: Provider ID from M(ebdruplab.semaphoreui.login_info).
    type: str
    required: true
  method:
    description: Login method. The callback always uses GET.
    type: str
    choices: [GET, POST]
    default: GET
  return_path:
    description: Local path to request after login, starting with a slash.
    type: str
  redirect_path:
    description: Path suffix after the callback route if present in the provider redirect.
    type: str
  state_cookie:
    description: The C(oauthstate) cookie returned by the login operation. Required for the callback.
    type: str
  code:
    description: Single-use authorization code from the provider. Required for the callback.
    type: str
  state:
    description: State returned by the provider for this login. Required for the callback.
    type: str
"""

EXAMPLES = r"""
- name: Start single sign-on
  ebdruplab.semaphoreui.login_oidc:
    host: https://semaphore.example.org
    port: 443
    provider: company
    return_path: /projects
  register: oidc
  no_log: true

- name: Submit the matching callback after provider authorization
  ebdruplab.semaphoreui.login_oidc:
    host: https://semaphore.example.org
    port: 443
    operation: redirect
    provider: company
    state_cookie: "{{ oidc.state_cookie }}"
    state: "{{ callback_state }}"
    code: "{{ callback_code }}"
  register: session
  no_log: true
"""

RETURN = r"""
status:
  description: Semaphore redirect status.
  type: int
  returned: after a request
location:
  description: Authorization URL or final redirect destination.
  type: str
  returned: after a request
state_cookie:
  description: Cookie to preserve for this sign-in.
  type: str
  returned: on login
session_cookie:
  description: Semaphore session for subsequent requests. Check it with M(ebdruplab.semaphoreui.login_status).
  type: str
  returned: on redirect
"""

from http.cookies import CookieError, SimpleCookie
from urllib.parse import quote, urlsplit

from ..module_utils.semaphore_endpoint import Semaphore, endpoint_path


def main():
    api = Semaphore(
        dict(
            operation=dict(type="str", choices=["login", "redirect"], default="login"),
            provider=dict(type="str", required=True),
            method=dict(type="str", choices=["GET", "POST"], default="GET"),
            return_path=dict(type="str"),
            redirect_path=dict(type="str"),
            state_cookie=dict(type="str", no_log=True),
            code=dict(type="str", no_log=True),
            state=dict(type="str", no_log=True),
        ),
        authenticated=False,
        sensitive=True,
        required_if=[["operation", "redirect", ["code", "state", "state_cookie"]]],
    )
    p = api.params
    login = p["operation"] == "login"
    path = "/auth/oidc/{provider}/" + p["operation"]
    headers = {}
    if login:
        if any(p[k] is not None for k in ("redirect_path", "code", "state", "state_cookie")):
            api.module.fail_json(msg="Callback arguments require operation=redirect.")
        target = p["return_path"]
        if target is not None and (not target.startswith("/") or target.startswith("//") or "\\" in target):
            api.module.fail_json(msg="Use a local return path starting with one slash.")
        query = {"return": target}
    else:
        if p["method"] != "GET" or p["return_path"] is not None:
            api.module.fail_json(msg="Callbacks require GET and do not accept return_path.")
        cookie = p["state_cookie"]
        if (
            not cookie.startswith("oauthstate=")
            or cookie == "oauthstate="
            or any(c in cookie for c in ";\r\n")
            or not p["code"]
            or not p["state"]
        ):
            api.module.fail_json(msg="Provide the original state cookie, authorization code and state.")
        headers["Cookie"] = cookie
        query = {"code": p["code"], "state": p["state"]}
        if p["redirect_path"]:
            suffix = p["redirect_path"]
            parts = (suffix[1:] if suffix.startswith("/") else suffix).split("/")
            if any(part in ("", ".", "..") or "\\" in part for part in parts):
                api.module.fail_json(msg="Supply a valid callback path suffix.")
            path += "/" + "/".join(quote(part, safe="") for part in parts)
    try:
        endpoint_path(path, p)
    except ValueError as exc:
        api.module.fail_json(msg=str(exc))
    if api.module.check_mode:
        api.module.exit_json(changed=False, check_mode=True, skipped_execution=True)
    _, status, response = api.call(p["method"], path, headers=headers, query=query, allow_redirect=True)
    location = response.get("Location")
    if status not in (302, 303, 307) or not location:
        api.module.fail_json(msg="Expected a Semaphore login redirect.", status=status)
    if login:
        try:
            target = urlsplit(location)
            if target.scheme not in ("http", "https") or not target.hostname or target.username is not None:
                raise ValueError
        except ValueError:
            api.module.fail_json(msg="Invalid provider authorization URL.", status=status)
    cookies = SimpleCookie()
    try:
        for line in response.get_all("Set-Cookie", []):
            cookies.load(line)
    except CookieError:
        api.module.fail_json(msg="Invalid cookie in the Semaphore redirect.", status=status)
    name = "oauthstate" if login else "semaphore"
    if name not in cookies or not cookies[name].value:
        api.module.fail_json(msg="Missing cookie in the Semaphore redirect.", status=status)
    key = "state_cookie" if login else "session_cookie"
    api.module.exit_json(
        changed=False, status=status, location=location, **{key: name + "=" + cookies[name].coded_value}
    )


if __name__ == "__main__":
    main()
