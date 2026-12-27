# SPDX-License-Identifier: MIT


class ModuleDocFragment:
    DOCUMENTATION = r"""
options:
  host:
    description: Semaphore server URL including the scheme and excluding the port.
    type: str
    required: true
  port:
    description: Semaphore HTTP or HTTPS port.
    type: int
    required: true
  validate_certs:
    description: Verify the server TLS certificate.
    type: bool
    default: true
  timeout:
    description: Socket timeout in seconds.
    type: int
    default: 30
"""
    AUTH = r"""
options:
  api_token:
    description: Bearer token. Supply this or O(session_cookie).
    type: str
  session_cookie:
    description: Cookie from M(ebdruplab.semaphoreui.login). Supply this or O(api_token).
    type: str
"""
