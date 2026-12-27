# SPDX-License-Identifier: MIT
"""Shared HTTP and Ansible behavior for Semaphore management endpoints."""

import json
from http.client import HTTPException
from string import Formatter
from urllib.error import HTTPError
from urllib.parse import quote, urlencode, urlsplit

from ansible.module_utils.basic import AnsibleModule
from ansible.module_utils.urls import open_url

from .semaphore_api import get_auth_headers


def endpoint_path(pattern, params):
    """Expand only the identifiers declared in a module's fixed route."""
    parts = {}
    for _, name, _, _ in Formatter().parse(pattern):
        if not name:
            continue
        value = params.get(name)
        if value is None or value in ("", ".", "..") or "/" in str(value) or "\\" in str(value):
            raise ValueError("Invalid or missing path parameter: " + name)
        parts[name] = quote(str(value), safe="")
    return pattern.format_map(parts)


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


def request(
    module,
    method,
    path,
    *,
    body=None,
    query=None,
    text=False,
    binary=False,
    sensitive=False,
    headers=None,
    allow_unauthorized=False,
):
    """Keep credentials on the configured origin. Never echo the body on failure."""
    params = module.params
    try:
        url = server_url(params) + endpoint_path(path, params)
        query_string = urlencode({k: v for k, v in (query or {}).items() if v is not None}, doseq=True)
        if query_string:
            url += "?" + query_string
        if headers is None:
            headers = get_auth_headers(params.get("session_cookie"), params.get("api_token"))
        data = json.dumps(body).encode("utf-8") if body is not None else None
        response = open_url(
            url,
            method=method,
            data=data,
            headers=headers,
            validate_certs=params["validate_certs"],
            timeout=params.get("timeout", 30),
            follow_redirects="none",
            use_netrc=False,
        )
        with response:
            status = response.getcode()
            raw = response.read()
            if not 200 <= status < 300:
                module.fail_json(msg=f"Unexpected HTTP status from {path}.", status=status)
            if response.headers.get_content_type() == "text/html":
                module.fail_json(msg="Semaphore returned HTML. Check the API base URL.", status=status)
            if binary:
                result = raw
            elif text:
                result = raw.decode("utf-8")
            elif raw.strip():
                result = json.loads(raw)
            else:
                result = None
            return result, status, response.headers
    except HTTPError as exc:
        # Some server errors reflect the submitted credentials or the entire payload.
        msg = f"Semaphore {method} {path} failed with HTTP {exc.code}"
        challenge = allow_unauthorized and exc.code == 401
        detail = None
        with exc:
            if challenge or not sensitive:
                try:
                    error = json.loads(exc.read(4096))
                    if isinstance(error, dict) and isinstance(error.get("error"), str):
                        detail = error["error"][:512]
                except (ValueError, OSError, HTTPException):
                    pass
        if challenge:
            return detail, exc.code, exc.headers
        if detail:
            msg += ": " + detail
        module.fail_json(msg=msg, status=exc.code)
    except (OSError, HTTPException, ValueError, TypeError) as exc:
        module.fail_json(
            msg=f"Semaphore {method} {path} failed ({type(exc).__name__}). Check connection and response format."
        )


class Semaphore:
    def __init__(self, options, *, sensitive=False, authenticated=True, **kwargs):
        spec = {
            "host": {"type": "str", "required": True},
            "port": {"type": "int", "required": True},
            "timeout": {"type": "int", "default": 30},
            "validate_certs": {"type": "bool", "default": True},
        }
        if authenticated:
            spec.update(api_token={"type": "str", "no_log": True}, session_cookie={"type": "str", "no_log": True})
            kwargs["required_one_of"] = [["api_token", "session_cookie"]]
        self.module = AnsibleModule(argument_spec=dict(spec, **options), supports_check_mode=True, **kwargs)
        self.params = self.module.params
        self.sensitive = sensitive
        try:
            server_url(self.params)
            if self.params["timeout"] <= 0:
                raise ValueError("timeout must be positive.")
        except ValueError as exc:
            self.module.fail_json(msg=str(exc))

    def call(self, method, path, **kwargs):
        return request(self.module, method, path, sensitive=self.sensitive, **kwargs)

    def fetch(self, path, expected, **kwargs):
        data, status, headers = self.call("GET", path, **kwargs)
        if data is None and expected is list:
            # Go marshals a nil slice as null.
            data = []
        if not isinstance(data, expected):
            self.module.fail_json(msg=f"Unexpected response type from {path}.", status=status)
        return data, status, headers

    def read(self, path, key, expected, **kwargs):
        data, status, _ = self.fetch(path, expected, **kwargs)
        self.module.exit_json(changed=False, status=status, **{key: data})

    def write(self, method, path, *, body=None, key=None, changed=True):
        # Validate even in check mode. Do not return or log write payloads.
        try:
            endpoint_path(path, self.params)
        except ValueError as exc:
            self.module.fail_json(msg=str(exc))
        if self.module.check_mode:
            self.module.exit_json(changed=changed, check_mode=True, skipped_execution=True)
        if not changed:
            self.module.exit_json(changed=False, status=200)
        data, status, _ = self.call(method, path, body=body)
        if key == "registration" and (not isinstance(data, dict) or not data.get("registration_token")):
            self.module.fail_json(msg="No registration token returned. Check runner support.", status=status)
        result = {key: data} if key and data is not None else {}
        self.module.exit_json(changed=True, status=status, **result)

    def set_field(self, method, path, field, default=None):
        """Use the object GET before a dedicated active or description write."""
        item, _, _ = self.fetch(path.rsplit("/", 1)[0], dict)
        value = self.params[field]
        self.write(method, path, body={field: value}, changed=item.get(field, default) != value)

    def resource(self, path, identifier, key, plural, *, fields=(), parent_ids=()):
        """List or manage a resource with a collection URL and an item URL."""
        operation = self.params["operation"]
        item = path + "/{" + identifier + "}"
        if operation == "list":
            self.read(path, plural, list)
        elif operation == "get":
            self.read(item, key, dict)
        elif operation == "delete":
            self.write("DELETE", item)
        elif operation in ("create", "update"):
            incoming = dict(self.params[key])
            if not incoming:
                self.module.fail_json(msg=f"Provide a non-empty {key} object.")
            identity = {name: self.params[name] for name in parent_ids}
            if operation == "update":
                field = "slug" if identifier == "role_slug" else "id"
                identity[field] = self.params[identifier]
            for name, value in identity.items():
                if incoming.pop(name, value) != value:
                    self.module.fail_json(msg=f"Conflicting {name} in {key}.")
            if operation == "create":
                if "id" in incoming:
                    self.module.fail_json(msg="Omit id when creating a resource.")
                self.write("POST", path, key=key, body=dict(incoming, **identity))
            else:
                current, _, _ = self.fetch(item, dict)
                # Keep only writable fields from GET. Never replay a server token.
                payload = {name: current[name] for name in fields if name in current}
                payload.update(incoming)
                payload.update(identity)
                changed = any(current.get(name) != value for name, value in incoming.items())
                self.write("PUT", item, key=key, body=payload, changed=changed)
        else:
            self.module.fail_json(msg="Unsupported resource operation.")
