"""Review-stage one-use deletion authorization store; not wired to delete tools.

Human approval must come from a separately authenticated operator channel.
No MCP approve tool exists. Existing mandatory token checks remain unchanged.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Callable

from .resources import validate_guest_id, validate_segment
from .protected_resources import enforce_protected_resources


def plan_digest(plan: dict) -> str:
    required = {"target", "node", "vmid", "operation", "config_digest", "volumes", "force", "purge"}
    if not required <= plan.keys():
        raise ValueError("Deletion plan is incomplete")
    validate_segment(plan["target"])
    validate_segment(plan["node"])
    validate_guest_id(plan["vmid"])
    if plan["operation"] not in {"delete_vm", "delete_container"}:
        raise ValueError("Unsupported approval operation")
    enforce_protected_resources(plan)
    if not isinstance(plan["force"], bool) or not isinstance(plan["purge"], bool):
        raise ValueError("Force and purge must be explicit booleans")
    if not isinstance(plan["config_digest"], str) or not plan["config_digest"]:
        raise ValueError("Fresh configuration digest required")
    if not isinstance(plan["volumes"], list) or any(not isinstance(v, str) for v in plan["volumes"]):
        raise ValueError("Exact volume identities required")
    normalized = {**plan, "vmid": str(plan["vmid"]), "volumes": sorted(plan["volumes"])}
    return hashlib.sha256(json.dumps(normalized, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


class DeletionApprovalStore:
    """SQLite transaction prevents reuse across processes. Pending is never approved."""

    def __init__(self, path: str | Path, *, can_approve: Callable[[str], bool] | None = None,
                 clock: Callable[[], float] = time.time):
        self.path, self.clock = str(path), clock
        self.can_approve = can_approve or (lambda principal: False)
        with self._connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS deletion_approval (id TEXT PRIMARY KEY, principal TEXT NOT NULL, digest TEXT NOT NULL, expires REAL NOT NULL, state TEXT NOT NULL, operator TEXT)")

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path, timeout=10)

    def request(self, plan: dict, principal: str, ttl_seconds: int = 300) -> str:
        if not principal or isinstance(ttl_seconds, bool) or not 1 <= ttl_seconds <= 900:
            raise ValueError("Authenticated principal and bounded approval lifetime required")
        digest = plan_digest(plan)
        request_id = str(uuid.uuid4())
        with self._connect() as db:
            db.execute("INSERT INTO deletion_approval VALUES (?,?,?,?,?,NULL)",
                       (request_id, principal, digest, self.clock() + ttl_seconds, "pending"))
        return request_id

    def approve(self, request_id: str, operator: str) -> bool:
        # Only a trusted operator adapter may supply the authenticated identity.
        if not operator or not self.can_approve(operator):
            raise PermissionError("Independent operator authentication required")
        with self._connect() as db:
            result = db.execute("UPDATE deletion_approval SET state='approved', operator=? WHERE id=? AND state='pending' AND expires>?",
                                (operator, request_id, self.clock()))
            return result.rowcount == 1

    def consume(self, request_id: str, fresh_plan: dict, principal: str) -> bool:
        digest = plan_digest(fresh_plan)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            result = db.execute("UPDATE deletion_approval SET state='consumed' WHERE id=? AND principal=? AND digest=? AND state='approved' AND expires>?",
                                (request_id, principal, digest, self.clock()))
            return result.rowcount == 1
