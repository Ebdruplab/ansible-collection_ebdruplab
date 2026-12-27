#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License

from base64 import b64encode
import hashlib
from http.client import HTTPConnection, HTTPSConnection, HTTPException
import os
import ssl
from urllib.parse import urlsplit

from ..module_utils.semaphore_api import get_auth_headers
from ..module_utils.semaphore_endpoint import Semaphore, server_url

DOCUMENTATION = r'''
---
module: websocket_status
short_description: Check WebSocket support on the Semaphore server
version_added: "1.0.0"
description:
  - Verify the authenticated WebSocket upgrade handshake at C(/api/ws).
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
author:
  - "Kristian Ebdrup (@kris9854)"
'''

EXAMPLES = r'''
- name: Check WebSocket endpoint
  ebdruplab.semaphoreui.websocket_status:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
'''

RETURN = r'''
reachable:
  description: Whether the API completed a valid WebSocket handshake.
  type: bool
  returned: always
status:
  description: HTTP status code from the handshake. Expected 101.
  type: int
  returned: always
'''

def probe(params):
    url = urlsplit(server_url(params) + "/ws")
    kwargs = {"timeout": params["timeout"]}
    if url.scheme == "https":
        if not params["validate_certs"]:
            kwargs["context"] = ssl._create_unverified_context()
        conn = HTTPSConnection(url.hostname, url.port, **kwargs)
    else:
        conn = HTTPConnection(url.hostname, url.port, **kwargs)

    nonce = b64encode(os.urandom(16)).decode("ascii")
    headers = get_auth_headers(params["session_cookie"], params["api_token"])
    headers.update({
        "Connection": "Upgrade",
        "Upgrade": "websocket",
        "Sec-WebSocket-Key": nonce,
        "Sec-WebSocket-Version": "13",
    })
    # RFC 6455 section 4.2.2. An ordinary HTTP 200 can be the UI fallback.
    challenge = (nonce + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode("ascii")
    expected = b64encode(hashlib.sha1(challenge, usedforsecurity=False).digest()).decode("ascii")
    try:
        conn.request("GET", url.path, headers=headers)
        with conn.getresponse() as response:
            tokens = response.getheader("Connection", "").lower().split(",")
            reachable = (
                response.status == 101
                and "upgrade" in (token.strip() for token in tokens)
                and response.getheader("Upgrade", "").lower() == "websocket"
                and response.getheader("Sec-WebSocket-Accept") == expected
            )
            return reachable, response.status
    finally:
        conn.close()


def main():
    api = Semaphore({})
    try:
        reachable, status = probe(api.params)
    except (OSError, HTTPException, ValueError) as exc:
        api.module.fail_json(msg=f"WebSocket handshake failed ({type(exc).__name__}).")
    api.module.exit_json(changed=False, reachable=reachable, status=status)


if __name__ == "__main__":
    main()
