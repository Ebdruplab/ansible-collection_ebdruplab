# SPDX-License-Identifier: MIT
"""Shared HTTP and Ansible behavior for Semaphore management endpoints."""

import json
from http.client import HTTPException
from string import Formatter
from urllib.error import HTTPError
from urllib.parse import quote, urlencode

from ansible.module_utils.basic import AnsibleModule
from ansible.module_utils.urls import open_url

from .semaphore_api import encode_json, get_auth_headers, read_body, server_url


def endpoint_path(pattern, params):
    """Expand only the identifiers declared in a module's fixed route."""
    if "{" not in pattern and "}" not in pattern:
        return pattern
    parts = {}
    for _, name, _, _ in Formatter().parse(pattern):
        if not name:
            continue
        value = params.get(name)
        segment = str(value) if value is not None else ""
        if segment in ("", ".", "..") or "/" in segment or "\\" in segment:
            raise ValueError("Invalid or missing path parameter: " + name)
        parts[name] = quote(segment, safe="")
    return pattern.format_map(parts)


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
    allow_not_found=False,
    allow_redirect=False,
    base_url=None,
    timeout=None,
    require_complete=False,
):
    """Keep credentials on the configured origin. Never echo the body on failure."""
    params = module.params
    try:
        url = (base_url or server_url(params)) + endpoint_path(path, params)
        if query:
            query_string = urlencode({k: v for k, v in query.items() if v is not None}, doseq=True)
            if query_string:
                url += "?" + query_string
        if headers is None:
            headers = get_auth_headers(params.get("session_cookie"), params.get("api_token"))
            if method == "GET" and not binary:
                headers["Accept-Encoding"] = "gzip"
        data = body if body is None or isinstance(body, bytes) else encode_json(body)
        response = open_url(
            url,
            method=method,
            data=data,
            headers=headers,
            validate_certs=params["validate_certs"],
            timeout=timeout if timeout is not None else params.get("timeout", 30),
            follow_redirects="none",
            use_netrc=False,
            # read_body handles compression after HTTP chunk framing.
            decompress=False,
        )
        with response:
            status = response.getcode()
            if not 200 <= status < 300:
                module.fail_json(msg=f"Unexpected HTTP status from {path}.", status=status)
            if response.headers.get_content_type() == "text/html":
                module.fail_json(msg="Semaphore returned HTML. Check the API base URL.", status=status)
            if require_complete and (
                status != 200
                or any(value.lower() != "false" for value in response.headers.get_all("X-Has-Next", []))
            ):
                module.fail_json(msg="Expected a complete resource list.", status=status)
            raw = read_body(response)
            if binary:
                result = raw
            elif text:
                result = raw.decode("utf-8")
            elif raw and not raw.isspace():
                result = json.loads(raw)
            else:
                result = None
            return result, status, response.headers
    except HTTPError as exc:
        # Some server errors reflect the submitted credentials or the entire payload.
        msg = f"Semaphore {method} {path} failed with HTTP {exc.code}"
        # Only explicitly opted-in callers can interpret these statuses.
        if (allow_not_found and exc.code == 404) or (allow_redirect and exc.code in (302, 303, 307)):
            exc.close()
            return None, exc.code, exc.headers
        challenge = allow_unauthorized and exc.code == 401
        detail = None
        with exc:
            if challenge or not sensitive:
                try:
                    error = json.loads(read_body(exc, 4096))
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
            spec.update(
                api_token={"type": "str", "no_log": True}, session_cookie={"type": "str", "no_log": True}
            )
            kwargs["required_one_of"] = [["api_token", "session_cookie"]]
        spec.update(options)
        self.module = AnsibleModule(argument_spec=spec, supports_check_mode=True, **kwargs)
        self.params = self.module.params
        self.sensitive = sensitive
        try:
            self.base_url = server_url(self.params)
            if self.params["timeout"] <= 0:
                raise ValueError("timeout must be positive.")
        except ValueError as exc:
            self.module.fail_json(msg=str(exc))

    def call(self, method, path, **kwargs):
        return request(self.module, method, path, base_url=self.base_url, sensitive=self.sensitive, **kwargs)

    def fetch(self, path, expected, **kwargs):
        data, status, headers = self.call("GET", path, **kwargs)
        if data is None and expected is list:
            # Go marshals a nil slice as null.
            data = []
        if not isinstance(data, expected):
            self.module.fail_json(msg=f"Unexpected response type from {path}.", status=status)
        return data, status, headers

    def records(self, path):
        """A missing or truncated response must never look like an empty collection."""
        raw, status, _ = self.call("GET", path, text=True, require_complete=True)
        try:
            rows = json.loads(raw)
        except (TypeError, ValueError):
            self.module.fail_json(msg="Invalid resource list from Semaphore.", status=status)
        if rows is None:  # Go nil slice
            return []
        if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
            self.module.fail_json(msg="Unexpected resource list from Semaphore.", status=status)
        return rows

    def lookup(self, path, match, *, parents=(), identifier="id"):
        """Find a single, scoped resource. An ambiguous or invalid list is an error."""
        if not match or any(
            value is None or (isinstance(value, str) and not value.strip()) for value in match.values()
        ):
            self.module.fail_json(msg="Provide a non-empty resource identifier for the lookup.")
        fields = tuple(match.items())
        scope = tuple((k, self.params[k]) for k in parents)
        found = None
        for row in self.records(path):
            # Validate every row, even after a match. A partial match is unsafe for writes.
            matches = True
            for key, expected in fields:
                actual = row.get(key)
                if type(actual) is not type(expected):
                    self.module.fail_json(msg="Unexpected resource identity or parent in list response.")
                if actual != expected:
                    matches = False
            for key, expected in scope:
                if row.get(key, expected) != expected:
                    self.module.fail_json(msg="Unexpected resource identity or parent in list response.")
            if not matches:
                continue
            if found is not None:
                self.module.fail_json(
                    msg="Several resources match. Resolve duplicates or use an ID-based module."
                )
            value = row.get(identifier)
            if identifier == "id" and not isinstance(match.get("id"), str):
                if type(value) is not int or value <= 0:
                    self.module.fail_json(msg="The matching resource has no valid ID.")
            elif value is None or (isinstance(value, str) and not value.strip()):
                self.module.fail_json(msg="The matching resource has no valid identifier.")
            found = row
        return found

    def delete(self, path, *, present=None, message=None, detail=False):
        """Check existence before deleting. Also tolerate a concurrent removal."""
        status = 200
        if present is not None:
            try:
                endpoint_path(path, self.params)
            except ValueError as exc:
                self.module.fail_json(msg=str(exc))
        if present is None:
            current, status, _ = self.call("GET", path, allow_not_found=True)
            present = status != 404
            if present and (status != 200 or not isinstance(current, dict) or not current):
                self.module.fail_json(msg="Expected a resource object before deletion.", status=status)
        if self.module.check_mode:
            self.module.exit_json(
                changed=present, deleted=False, status=status, check_mode=True, skipped_execution=True
            )
        result = {}
        if present:
            data, status, _ = self.call("DELETE", path, allow_not_found=True)
            present = status != 404
            if detail:
                result["detail"] = data
        if message:
            result["msg"] = message if present else "Resource already absent."
        self.module.exit_json(changed=present, deleted=present, status=status, **result)

    def read(self, path, key, expected, **kwargs):
        data, status, _ = self.fetch(path, expected, **kwargs)
        self.module.exit_json(changed=False, status=status, **{key: data})

    def write(self, method, path, *, body=None, key=None, changed=True):
        # request() validates the path for actual writes. Validate skipped writes here.
        if self.module.check_mode or not changed:
            try:
                endpoint_path(path, self.params)
            except ValueError as exc:
                self.module.fail_json(msg=str(exc))
            if self.module.check_mode:
                self.module.exit_json(changed=changed, check_mode=True, skipped_execution=True)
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

    def reuse_resource(self, path, identifier, key, incoming, fields, parents, match_fields):
        """Keep initial registration credentials out of repeat results."""
        match = {k: incoming.get(k) for k in match_fields}
        if key == "role" and incoming.get("slug"):
            match = {"slug": incoming["slug"]}
        if key == "host_config" and incoming.get("type"):
            match["type"] = incoming["type"]
        existing = self.lookup(
            path, match, parents=parents, identifier="slug" if identifier == "role_slug" else "id"
        )
        if existing is None:
            return
        if key == "permission" and existing.get("permissions") != incoming["permissions"]:
            self.module.fail_json(msg="Grant exists with a different mask. Use operation=update.")
        safe = {
            k: existing[k]
            for k in ("id", *parents, *fields)
            if k in existing and k not in ("secret", "params", "webhook")
        }
        self.module.exit_json(changed=False, status=200, **{key: safe})

    def resource(self, path, identifier, key, plural, *, fields=(), parent_ids=(), match_fields=("name",)):
        """List or manage a resource with a collection URL and an item URL."""
        operation = self.params["operation"]
        item = path + "/{" + identifier + "}"
        if operation == "list":
            self.read(path, plural, list)
        elif operation == "get":
            self.read(item, key, dict)
        elif operation == "delete":
            self.delete(item)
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
                if self.params["state"] == "present":
                    self.reuse_resource(path, identifier, key, incoming, fields, parent_ids, match_fields)
                incoming.update(identity)
                self.write("POST", path, key=key, body=incoming)
            else:
                current, status, _ = self.fetch(item, dict)
                if status != 200 or any(current.get(k, v) != v for k, v in identity.items()):
                    self.module.fail_json(msg="Mismatched or incomplete resource response.", status=status)
                if key == "runner" and isinstance(incoming.get("tags"), list):
                    tags = incoming["tags"]
                    existing_tags = current.get("tags") or []
                    if not all(isinstance(tag, str) for tag in tags):
                        self.module.fail_json(msg="Runner tags must be strings.")
                    if isinstance(existing_tags, list) and all(isinstance(tag, str) for tag in existing_tags):
                        if set(existing_tags) == set(tags):
                            incoming.pop("tags")
                changed = any(current.get(name) != value for name, value in incoming.items())
                method = self.params.get("update_method", "PUT")
                if not changed or self.module.check_mode:
                    return self.write(method, item, changed=changed)
                # Never replay a server token or a masked storage credential.
                payload = {name: current[name] for name in fields if name in current and name != "secret"}
                payload.update(incoming)
                payload.update(identity)
                self.write(method, item, key=key, body=payload)
        else:
            self.module.fail_json(msg="Unsupported resource operation.")
