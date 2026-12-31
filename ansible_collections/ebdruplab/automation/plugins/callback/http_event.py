# -*- coding: utf-8 -*-
# Copyright (c) 2026, Kristian Ebdrup
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

DOCUMENTATION = r"""
---
name: http_event
short_description: Send Ansible playbook result events to HTTP endpoints
description:
  - Sends an HTTP request when an Ansible playbook finishes.
  - Supports separate URLs for success, failure, and unreachable results.
  - Supports token authentication, status headers, custom headers, and host headers.
  - Supports configuration from ansible.cfg and environment variables.
type: aggregate
requirements:
  - ansible-core
options:
  enabled:
    description:
      - Enables or disables the callback plugin.
    type: bool
    default: false
    ini:
      - section: callback_http_event
        key: enabled
    env:
      - name: EBDRUPLAB_AUTOMATION_HTTP_EVENT_ENABLED

  success_url:
    description:
      - HTTP endpoint called when the playbook completes successfully.
    type: str
    required: false
    ini:
      - section: callback_http_event
        key: success_url
    env:
      - name: EBDRUPLAB_AUTOMATION_HTTP_EVENT_SUCCESS_URL

  failure_url:
    description:
      - HTTP endpoint called when one or more hosts fail.
    type: str
    required: false
    ini:
      - section: callback_http_event
        key: failure_url
    env:
      - name: EBDRUPLAB_AUTOMATION_HTTP_EVENT_FAILURE_URL

  unreachable_url:
    description:
      - HTTP endpoint called when one or more hosts are unreachable.
    type: str
    required: false
    ini:
      - section: callback_http_event
        key: unreachable_url
    env:
      - name: EBDRUPLAB_AUTOMATION_HTTP_EVENT_UNREACHABLE_URL

  auth_token:
    description:
      - Authentication token value added to the configured authentication header.
      - No authentication header is sent when this value is empty.
    type: str
    required: false
    ini:
      - section: callback_http_event
        key: auth_token
    env:
      - name: EBDRUPLAB_AUTOMATION_HTTP_EVENT_AUTH_TOKEN

  auth_header:
    description:
      - Header key used for authentication.
    type: str
    default: Authorization
    ini:
      - section: callback_http_event
        key: auth_header
    env:
      - name: EBDRUPLAB_AUTOMATION_HTTP_EVENT_AUTH_HEADER

  auth_scheme:
    description:
      - Authentication scheme prepended to the token.
      - Use an empty value to send the raw token.
    type: str
    default: Bearer
    ini:
      - section: callback_http_event
        key: auth_scheme
    env:
      - name: EBDRUPLAB_AUTOMATION_HTTP_EVENT_AUTH_SCHEME

  status_header:
    description:
      - Header key containing the final Ansible job status.
      - The value is one of C(success), C(failure), or C(unreachable).
    type: str
    default: X-Ansible-Job-Status
    ini:
      - section: callback_http_event
        key: status_header
    env:
      - name: EBDRUPLAB_AUTOMATION_HTTP_EVENT_STATUS_HEADER

  extra_headers:
    description:
      - Additional static headers.
      - Format is comma-separated key/value pairs.
      - 'Example: C(X-Source=ansible,X-Environment=production).'
    type: str
    required: false
    ini:
      - section: callback_http_event
        key: extra_headers
    env:
      - name: EBDRUPLAB_AUTOMATION_HTTP_EVENT_EXTRA_HEADERS

  host_header:
    description:
      - Optional header key containing affected host names.
      - The value is a comma-separated list of hosts relevant to the final status.
    type: str
    required: false
    ini:
      - section: callback_http_event
        key: host_header
    env:
      - name: EBDRUPLAB_AUTOMATION_HTTP_EVENT_HOST_HEADER

  timeout:
    description:
      - HTTP request timeout in seconds.
    type: int
    default: 10
    ini:
      - section: callback_http_event
        key: timeout
    env:
      - name: EBDRUPLAB_AUTOMATION_HTTP_EVENT_TIMEOUT

  validate_certs:
    description:
      - Validate TLS certificates when using HTTPS.
    type: bool
    default: true
    ini:
      - section: callback_http_event
        key: validate_certs
    env:
      - name: EBDRUPLAB_AUTOMATION_HTTP_EVENT_VALIDATE_CERTS

  method:
    description:
      - HTTP method used for callback requests.
    type: str
    default: POST
    choices:
      - POST
      - PUT
      - PATCH
    ini:
      - section: callback_http_event
        key: method
    env:
      - name: EBDRUPLAB_AUTOMATION_HTTP_EVENT_METHOD

  send_body:
    description:
      - Send a JSON request body with playbook result details.
    type: bool
    default: true
    ini:
      - section: callback_http_event
        key: send_body
    env:
      - name: EBDRUPLAB_AUTOMATION_HTTP_EVENT_SEND_BODY
"""

import json
import socket
from typing import Any
from typing import Dict
from typing import Optional
from urllib.error import HTTPError
from urllib.error import URLError

from ansible.module_utils.urls import open_url
from ansible_collections.ebdruplab.automation.plugins.plugin_utils.events import (
    EventCallbackBase,
    PlaybookSummary,
)

CALLBACK_VERSION = 2.0
CALLBACK_TYPE = "aggregate"
CALLBACK_NAME = "ebdruplab.automation.http_event"
CALLBACK_NEEDS_ENABLED = True


class CallbackModule(EventCallbackBase):
    CALLBACK_VERSION = CALLBACK_VERSION
    CALLBACK_TYPE = CALLBACK_TYPE
    CALLBACK_NAME = CALLBACK_NAME
    CALLBACK_NEEDS_ENABLED = CALLBACK_NEEDS_ENABLED

    def v2_playbook_on_stats(self, stats: Any) -> None:
        self._ensure_options_loaded()

        if not self._get_bool("enabled"):
            return

        urls = {status: self._get_str("%s_url" % status) for status in PlaybookSummary.STATUSES}
        if not any(urls.values()):
            self._display.vvv("ebdruplab.automation.http_event: no URL configured")
            return

        send_body = self._get_bool("send_body", default=True)
        summary = PlaybookSummary(stats, keep_counts=send_body)
        status = summary.status
        url = urls[status]

        if not url:
            self._display.vvv(
                "ebdruplab.automation.http_event: no URL configured for status '%s'" % status
            )
            return

        headers = self._build_headers(summary)
        body = self._build_body(summary) if send_body else None

        self._send_request(url=url, headers=headers, body=body)

    def _build_headers(self, summary: PlaybookSummary) -> Dict[str, str]:
        headers: Dict[str, str] = {
            "Content-Type": "application/json",
            "User-Agent": "ebdruplab.automation.http_event",
        }

        auth_token = self._get_str("auth_token")
        if auth_token:
            auth_header = self._get_str("auth_header") or "Authorization"
            auth_scheme = self._get_str("auth_scheme")
            headers[auth_header] = "%s %s" % (auth_scheme, auth_token) if auth_scheme else auth_token

        status_header = self._get_str("status_header") or "X-Ansible-Job-Status"
        headers[status_header] = summary.status

        host_header = self._get_str("host_header")
        if host_header:
            headers[host_header] = ",".join(summary.affected)

        headers.update(self._parse_extra_headers(self._get_str("extra_headers")))

        return headers

    @staticmethod
    def _build_body(summary: PlaybookSummary) -> bytes:
        payload = {
            "status": summary.status,
            "hosts": summary.affected,
            "summary": summary.counts,
            "failed_hosts": summary.failed,
            "unreachable_hosts": summary.unreachable,
            "ok_hosts": summary.hosts_with_count("ok"),
            "changed_hosts": summary.hosts_with_count("changed"),
        }
        return json.dumps(payload, sort_keys=True).encode("utf-8")

    def _send_request(
        self,
        url: str,
        headers: Dict[str, str],
        body: Optional[bytes],
    ) -> None:
        method = (self._get_str("method") or "POST").upper()
        timeout = self._get_int("timeout", default=10)
        validate_certs = self._get_bool("validate_certs", default=True)

        try:
            with open_url(
                url,
                data=body,
                headers=headers,
                method=method,
                timeout=timeout,
                validate_certs=validate_certs,
            ) as response:
                self._display.vvv(
                    "ebdruplab.automation.http_event: callback sent successfully, status_code=%s"
                    % getattr(response, "status", "unknown")
                )

        except HTTPError as exc:
            exc.close()
            self._display.warning(
                "ebdruplab.automation.http_event: callback failed with HTTP status %s"
                % exc.code
            )

        except URLError as exc:
            self._display.warning(
                "ebdruplab.automation.http_event: callback failed: %s"
                % exc.reason
            )

        except socket.timeout:
            self._display.warning(
                "ebdruplab.automation.http_event: callback timed out after %s seconds"
                % timeout
            )

        except Exception as exc:
            self._display.warning(
                "ebdruplab.automation.http_event: callback failed: %s"
                % exc
            )

    @staticmethod
    def _parse_extra_headers(value: Optional[str]) -> Dict[str, str]:
        headers: Dict[str, str] = {}

        if not value:
            return headers

        for item in value.split(","):
            item = item.strip()

            if not item or "=" not in item:
                continue

            key, header_value = item.split("=", 1)
            key = key.strip()
            header_value = header_value.strip()

            if key:
                headers[key] = header_value

        return headers
