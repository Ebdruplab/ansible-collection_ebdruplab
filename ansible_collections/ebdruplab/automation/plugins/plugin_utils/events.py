# -*- coding: utf-8 -*-
# Copyright (c) 2026, Kristian Ebdrup
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""Shared controller-side utilities for the playbook notification callbacks."""

from typing import Any, Dict, List, Optional

from ansible.plugins.callback import CallbackBase


class PlaybookSummary:
    """Summarize each host once and keep all host groups in the same order."""

    STATUSES = ("failure", "unreachable", "success")

    def __init__(self, stats: Any, *, keep_counts: bool = True) -> None:
        self.hosts = sorted(stats.processed)
        self.counts: Dict[str, Dict[str, int]] = {}
        self.failed: List[str] = []
        self.unreachable: List[str] = []

        for host in self.hosts:
            counts = stats.summarize(host)
            if int(counts.get("failures", 0)) > 0:
                self.failed.append(host)
            if int(counts.get("unreachable", 0)) > 0:
                self.unreachable.append(host)
            if keep_counts:
                self.counts[host] = counts

        if self.failed:
            self.status = "failure"
            self.affected = self.failed
        elif self.unreachable:
            self.status = "unreachable"
            self.affected = self.unreachable
        else:
            self.status = "success"
            self.affected = self.hosts

    def hosts_with_count(self, key: str) -> List[str]:
        return [host for host, counts in self.counts.items() if int(counts.get(key, 0)) > 0]


class EventCallbackBase(CallbackBase):
    """Load Ansible options and normalize values consistently across callbacks."""

    def __init__(self) -> None:
        super().__init__()
        self._options_loaded = False

    def set_options(
        self,
        task_keys: Optional[Dict[str, Any]] = None,
        var_options: Optional[Dict[str, Any]] = None,
        direct: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().set_options(task_keys=task_keys, var_options=var_options, direct=direct)
        self._options_loaded = True

    def _ensure_options_loaded(self) -> None:
        if not self._options_loaded:
            try:
                self.set_options()
            except Exception:
                pass

    def _get_str(self, option_name: str) -> Optional[str]:
        value = self.get_option(option_name)

        if value is None:
            return None

        value = str(value).strip()

        if value == "":
            return None

        return value

    def _get_int(self, option_name: str, default: int) -> int:
        value = self.get_option(option_name)

        if value is None or str(value).strip() == "":
            return default

        try:
            return int(value)
        except ValueError:
            return default

    def _get_bool(self, option_name: str, default: bool = False) -> bool:
        value = self.get_option(option_name)

        if value is None:
            return default

        if isinstance(value, bool):
            return value

        return str(value).strip().lower() in {
            "1",
            "yes",
            "y",
            "true",
            "t",
            "on",
            "enabled",
        }
