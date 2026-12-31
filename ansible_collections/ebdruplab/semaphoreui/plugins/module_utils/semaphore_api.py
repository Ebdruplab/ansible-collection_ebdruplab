# SPDX-License-Identifier: MIT
"""HTTP transport and shared helpers for Semaphore modules."""

import gzip
import json
import ssl
import urllib.error
import urllib.request
import zlib
from urllib.parse import urlsplit

__all__ = [
    "encode_json",
    "read_body",
    "server_url",
    "semaphore_get",
    "semaphore_post",
    "semaphore_put",
    "semaphore_delete",
    "semaphore_request",
    "semaphore_request_allow_status",
    "semaphore_get_json",
    "get_auth_headers",
    "exit_check_mode",
    "sanitize_check_mode_value",
]


def server_url(params):
    host = urlsplit(params["host"])
    port = params["port"]
    if (
        host.scheme not in ("http", "https")
        or not host.hostname
        or host.username is not None
        or host.port is not None
        or host.query
        or host.fragment
        or not 1 <= port <= 65535
    ):
        raise ValueError("Supply host as http(s)://hostname and port separately.")
    return f"{host.scheme}://{host.netloc}:{port}{host.path.rstrip('/')}/api"


def semaphore_get(url, validate_certs=True, headers=None):
    return semaphore_request("GET", url, headers=headers, validate_certs=validate_certs)


def semaphore_post(url, body=None, headers=None, validate_certs=True):
    return semaphore_request("POST", url, body=body, headers=headers, validate_certs=validate_certs)


def semaphore_delete(url, headers=None, validate_certs=True):
    return semaphore_request("DELETE", url, headers=headers, validate_certs=validate_certs)


def semaphore_put(url, body=None, headers=None, validate_certs=True):
    return semaphore_request("PUT", url, body=body, headers=headers, validate_certs=validate_certs)


def encode_json(body):
    """Serialize a JSON request once, without formatting whitespace."""
    return json.dumps(body, separators=(",", ":")).encode("utf-8")


def read_body(response, limit=None):
    """Decode after HTTP transfer framing, including chunked gzip responses."""
    if response.headers.get("Content-Encoding", "").lower() == "gzip":
        try:
            with gzip.GzipFile(fileobj=response, mode="rb") as stream:
                return stream.read() if limit is None else stream.read(limit)
        except (EOFError, zlib.error) as exc:
            raise OSError("Invalid gzip response from Semaphore.") from exc
    return response.read() if limit is None else response.read(limit)


def semaphore_request(method, url, body=None, headers=None, validate_certs=True):
    """Return the response text, status and Set-Cookie, raising on HTTP errors."""
    return _request(method, url, body, headers, validate_certs, allow_status=False)


def semaphore_request_allow_status(method, url, body=None, headers=None, validate_certs=True, *, read_status=None):
    """Return text, status and Set-Cookie. Optionally skip bodies for all but one status."""
    return _request(method, url, body, headers, validate_certs, allow_status=True, read_status=read_status)


def _request(method, url, body, headers, validate_certs, *, allow_status, read_status=None):
    if isinstance(body, dict):
        body = encode_json(body)
    req = urllib.request.Request(url, data=body, headers=headers or {}, method=method)
    if method == "GET" and not req.has_header("Accept-encoding"):
        req.add_header("Accept-Encoding", "gzip")

    options = {}
    if url.startswith("https") and not validate_certs:
        options["context"] = ssl._create_unverified_context()
    try:
        with urllib.request.urlopen(req, **options) as response:
            status = response.getcode()
            text = read_body(response).decode().strip() if read_status in (None, status) else ""
            return text, status, response.getheader("Set-Cookie")
    except urllib.error.HTTPError as exc:
        with exc:
            text = read_body(exc).decode() if read_status in (None, exc.code) else ""
            if allow_status:
                return text, exc.code, exc.headers.get("Set-Cookie")
            raise ConnectionError(f"{method} failed with status {exc.code}: {text}") from exc
    except urllib.error.URLError as exc:
        raise ConnectionError(f"Failed to connect to {url}: {exc}") from exc


_CHECK_MODE_REDACT_KEYS = {
    "api_token",
    "auth_secret",
    "auth_secret_id",
    "cookie",
    "login_password",
    "passphrase",
    "password",
    "private_key",
    "secret",
    "session_cookie",
    "ssh",
    "token",
    "vault_password",
}


def get_auth_headers(session_cookie=None, api_token=None):
    headers = {}
    if api_token:
        headers["Authorization"] = f"Bearer {api_token}"
    elif session_cookie:
        headers["Cookie"] = session_cookie
    else:
        raise ValueError("Either session_cookie or api_token must be provided.")
    headers["Content-Type"] = "application/json"
    return headers


def sanitize_check_mode_value(value, key=None):
    if key and key.lower() in _CHECK_MODE_REDACT_KEYS:
        return "<redacted>"

    if isinstance(value, dict):
        return {
            item_key: sanitize_check_mode_value(item_value, item_key)
            for item_key, item_value in value.items()
        }

    if isinstance(value, list):
        return [sanitize_check_mode_value(item) for item in value]

    if isinstance(value, tuple):
        return tuple(sanitize_check_mode_value(item) for item in value)

    return value


def semaphore_get_json(url, headers=None, validate_certs=True):
    body, status, cookie = semaphore_request_allow_status(
        "GET",
        url,
        headers=headers,
        validate_certs=validate_certs,
    )

    parsed = None
    if isinstance(body, str) and body:
        try:
            parsed = json.loads(body)
        except ValueError:
            parsed = None
    elif body not in ("", None):
        parsed = body

    return parsed, body, status, cookie


def exit_check_mode(module, action=None, planned=None, changed=True):
    module_name = getattr(module, "_name", None)
    planned_action = action or module_name or "write_operation"
    planned_payload = planned if planned is not None else module.params

    module.exit_json(
        changed=changed,
        check_mode=True,
        skipped_execution=True,
        planned_action=planned_action,
        planned=sanitize_check_mode_value(planned_payload),
    )
