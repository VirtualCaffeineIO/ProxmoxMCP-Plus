"""Conservative vzdump selector evaluation; no API calls or mutations."""
from __future__ import annotations

import re
from typing import Any


def flag(value: Any) -> bool:
    if type(value) not in (bool, int, str) or value not in (True, False, 0, 1, "0", "1"):
        raise ValueError("Invalid boolean")
    return value in (True, 1, "1")


def guest_ids(value: Any) -> set[str]:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Invalid guest ID list")
    # Legacy jobs can contain NUL-separated lists; native split_list gives that precedence.
    parts = value.split("\0") if "\0" in value else re.split(r"[\s,;]+", value.strip())
    if any(not re.fullmatch(r"[1-9][0-9]{0,8}", p) for p in parts):
        raise ValueError("Invalid guest ID list")
    return set(parts)


def selection(job: dict[str, Any], node: str, vmid: str, pool_match: bool | None = None) -> dict[str, Any]:
    """None means unknown, never an empty successful dependency result.

    Pool absence is deliberately unknown because API member lists can be filtered.
    Unsupported tag selectors and conflicting fields are not silently interpreted.
    """
    try:
        enabled = flag(job.get("enabled", 1))
        all_guests = flag(job.get("all", 0))
        explicit = guest_ids(job["vmid"]) if "vmid" in job else None
        excluded = guest_ids(job["exclude"]) if "exclude" in job else set()
        pool = job.get("pool")
        if pool is not None and (not isinstance(pool, str) or not pool):
            raise ValueError("Invalid pool")
        if (explicit is not None and (all_guests or pool or excluded)) or (pool and (all_guests or excluded)):
            raise ValueError("Conflicting selectors")
        if any("tag" in key.lower() for key in job):
            raise ValueError("Unsupported tag selector")
        job_node = job.get("node")
        if job_node is not None and (not isinstance(job_node, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", job_node)):
            raise ValueError("Invalid node")
        included: bool | None
        if job_node is not None and job_node != node:
            included, reason = False, "different_node"
        elif explicit is not None:
            included, reason = vmid in explicit, "explicit_guest_list"
        elif pool:
            included, reason = pool_match, "pool_membership" if pool_match else "pool_membership_unverified"
        elif all_guests or "exclude" in job:
            included, reason = vmid not in excluded, "all_except_excluded"
        else:
            included, reason = None, "missing_selector"
        return {"included": included, "enabled": enabled, "reason": reason}
    except (TypeError, ValueError):
        return {"included": None, "enabled": None, "reason": "unsupported_or_malformed_selector"}
