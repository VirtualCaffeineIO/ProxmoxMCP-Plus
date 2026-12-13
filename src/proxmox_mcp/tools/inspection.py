"""VCIO native-API inspection. Never executes commands or submits mutations."""
from __future__ import annotations

import re
import json
from typing import Any, Callable
from mcp.types import TextContent

from proxmox_mcp.security.resources import validate_guest_id, validate_segment
from proxmox_mcp.security.protected_resources import enforce_protected_resources
from proxmox_mcp.tools.base import ProxmoxTool
from proxmox_mcp.tools.backup_selection import selection


def protect_guest(node: str, vmid: str, kind: str) -> None:
    """Fail-closed runtime protection; deployment identifiers stay outside Git."""
    enforce_protected_resources({"vmid": vmid})
    if kind not in {"qemu", "lxc"}:
        raise ValueError("Guest kind must be qemu or lxc")
    validate_segment(node)
    validate_guest_id(vmid)


def redact(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: "[REDACTED]" if re.search(
            r"password|secret|token|private.?key|^cipassword$|^args$|environment", k, re.I
        ) else redact(v) for k, v in value.items()}
    if isinstance(value, list):
        return [redact(v) for v in value]
    return value


def references(config: dict[str, Any], volumes: set[str]) -> set[str]:
    """Exact volume references, including unused disks and snapshot state."""
    found: set[str] = set()
    for value in config.values():
        if isinstance(value, str):
            first = value.split(",", 1)[0]
            if first in volumes:
                found.add(first)
    return found


class InspectionTools(ProxmoxTool):
    """Evidence reports distinguish absent data from an empty, successful read."""

    @staticmethod
    def _json_fmt(value: Any) -> list:
        return [TextContent(type="text", text=json.dumps(value))]

    def _read(self, call: Callable[[], Any], expected: type) -> dict[str, Any]:
        try:
            data = call()
            if isinstance(data, dict) and set(data) == {"data"}:
                data = data["data"]
            if not isinstance(data, expected) or (isinstance(data, list) and any(not isinstance(r, dict) for r in data)):
                return {"ok": False, "code": "MALFORMED_RESPONSE"}
            return {"ok": True, "data": redact(data)}
        except Exception as exc:
            status = getattr(exc, "status_code", None)
            code = {401: "AUTHENTICATION_FAILED", 403: "API_PERMISSION_DENIED",
                    404: "ENDPOINT_OR_RESOURCE_UNAVAILABLE", 501: "UNSUPPORTED_OPERATION"}.get(
                        status if isinstance(status, int) else 0, "READ_FAILED")
            # Raw API errors may contain credentials or backend configuration.
            return {"ok": False, "code": code, "http_status": status}

    def get_host_capabilities(self, node: str) -> list:
        validate_segment(node)
        return self._json_fmt({"node": node, "version": self._read(self.proxmox.version.get, dict),
                               "status": self._read(self.proxmox.nodes(node).status.get, dict),
                               "read_only": True, "version_scope": "configured API endpoint"})

    def get_effective_permissions(self, path: str = "/") -> list:
        if not re.fullmatch(r"/(?:[A-Za-z0-9_.:@-]+(?:/[A-Za-z0-9_.:@-]+)*)?", path) or any(p in {".", ".."} for p in path.split("/")):
            raise ValueError("Invalid ACL path")
        # No userid/tokenid input: inspect the authenticated API principal only.
        result = self._read(lambda: self.proxmox.access.permissions.get(path=path), dict)
        return self._json_fmt({"path": path, "permissions": result,
                               "zero_value_means": "granted without propagation, not denied"})

    def get_guest_details(self, node: str, vmid: str, vm_type: str = "qemu") -> list:
        protect_guest(node, vmid, vm_type)
        guest = getattr(self.proxmox.nodes(node), vm_type)(vmid)
        report: dict[str, Any] = {"node": node, "vmid": vmid, "vm_type": vm_type}
        for name, call, expected in [
            ("config", guest.config.get, dict), ("pending", guest.pending.get, list),
            ("status", guest.status.current.get, dict), ("snapshots", guest.snapshot.get, list),
        ]:
            report[name] = self._read(call, expected)
        report["complete"] = all(report[k]["ok"] for k in ("config", "pending", "status", "snapshots"))
        return self._json_fmt(report)

    def list_storage_volumes(self, node: str, storage: str) -> list:
        validate_segment(node)
        validate_segment(storage)
        content = self._read(self.proxmox.nodes(node).storage(storage).content.get, list)
        if content["ok"]:
            content["data"] = [{k: v for k, v in row.items() if k in {
                "volid", "vmid", "parent", "format", "size", "approximate-size", "used", "content", "vtype"
            }} for row in content["data"] if isinstance(row, dict)]
        return self._json_fmt({"node": node, "storage": storage, "volumes": content,
                               "physical_reclaimable_bytes": None,
                               "usage_semantics": "API size/used are plugin-specific; not proof of physical reclaimability"})

    def get_dependency_inventory(self) -> list:
        report: dict[str, Any] = {}
        for label, call in [("ha", self.proxmox.cluster.ha.resources.get),
                            ("replication", self.proxmox.cluster.replication.get),
                            ("backup_jobs", self.proxmox.cluster.backup.get),
                            ("pools", self.proxmox.pools.get)]:
            report[label] = self._read(call, list)
        report["complete"] = all(report[k]["ok"] for k in ("ha", "replication", "backup_jobs", "pools"))
        return self._json_fmt(report)

    def get_guest_backup_dependencies(self, node: str, vmid: str, vm_type: str = "qemu") -> list:
        """Resolve visible schedule selectors without inspecting other guest configs."""
        protect_guest(node, vmid, vm_type)
        guest_status = self._read(getattr(self.proxmox.nodes(node), vm_type)(vmid).status.current.get, dict)
        jobs = self._read(self.proxmox.cluster.backup.get, list)
        results: list[dict[str, Any]] = []
        pools: dict[str, Any] = {}
        unknowns = []
        if not guest_status["ok"] or not guest_status.get("data", {}).get("status"):
            unknowns.append("Guest identity/status could not be verified at the requested node")
        if not jobs["ok"]:
            unknowns.append("Scheduled backup inventory unavailable")
        for job in jobs.get("data", [])[:1000]:
            result = selection(job, node, vmid)
            pool = job.get("pool")
            if result["reason"] == "pool_membership_unverified" and isinstance(pool, str):
                try:
                    validate_segment(pool)
                    if pool not in pools:
                        pools[pool] = self._read(self.proxmox.pools(pool).get, dict)
                    members = pools[pool].get("data", {}).get("members")
                    if pools[pool]["ok"] and isinstance(members, list):
                        if any(isinstance(m, dict) and str(m.get("vmid")) == vmid
                               and m.get("type") == vm_type and m.get("node") == node for m in members):
                            result = selection(job, node, vmid, pool_match=True)
                except ValueError:
                    pass  # Nested/unsupported pool identifiers remain unknown, never interpolated.
            if not guest_status["ok"] or not guest_status.get("data", {}).get("status"):
                result["included"] = None
                result["reason"] = "guest_identity_unverified"
            if result["included"] is None:
                unknowns.append("One or more backup selections could not be resolved")
            # Do not expose arbitrary job fields (hooks, notification addresses, etc.).
            results.append({"job_id": job.get("id"), **result})
        if len(jobs.get("data", [])) > 1000:
            unknowns.append("Backup inspection bound reached")
        return self._json_fmt({"node": node, "vmid": vmid, "vm_type": vm_type,
                               "jobs": results, "inventory": {k: v for k, v in jobs.items() if k != "data"},
                               "pool_reads": {k: {f: v for f, v in r.items() if f != "data"} for k, r in pools.items()},
                               "selection_resolution_complete": not unknowns,
                               "complete": False, "unknowns": unknowns,
                               "coverage_note": "Visible scheduled jobs only; filtered pool absence and external dependencies are not proven absent",
                               "deletion_authorized": False})

    def inspect_storage_references(self, node: str, storage: str) -> list:
        """Candidate detection only: incomplete/hidden references never mean orphan."""
        validate_segment(node)
        validate_segment(storage)
        volumes = self._read(self.proxmox.nodes(node).storage(storage).content.get, list)
        guests = self._read(lambda: self.proxmox.cluster.resources.get(type="vm"), list)
        unknowns: list[str] = []
        if not volumes["ok"] or not guests["ok"]:
            return self._json_fmt({"complete": False, "volumes": volumes, "inventory": guests,
                                   "candidates": [], "deletion_authorized": False})
        ids = {v["volid"] for v in volumes["data"] if isinstance(v, dict) and isinstance(v.get("volid"), str)}
        found: dict[str, list[dict]] = {v: [] for v in ids}
        # API inventories are permission-filtered. Even successful enumeration cannot prove completeness.
        unknowns.append("API guest inventory may omit inaccessible guests; no orphan is proven")
        for row in guests["data"][:1000]:
            if not isinstance(row, dict) or row.get("type") not in {"qemu", "lxc"} or not row.get("node") or not row.get("vmid"):
                unknowns.append("Malformed guest inventory record")
                continue
            guest_node, vmid, kind = row["node"], str(row["vmid"]), row["type"]
            # A local volid on another node can name a completely unrelated zvol.
            # Remote/shared references require backend identity verification and are not merged here.
            if guest_node != node:
                unknowns.append("Other-node volume references need verified shared backend identity")
                continue
            try:
                protect_guest(guest_node, vmid, kind)
            except (PermissionError, ValueError):
                unknowns.append("Protected or invalid guest was not inspected")
                continue
            guest = getattr(self.proxmox.nodes(guest_node), kind)(vmid)
            configs = [("current", self._read(guest.config.get, dict))]
            pending = self._read(guest.pending.get, list)
            if pending["ok"]:
                configs.append(("pending", {"ok": True, "data": {
                    str(i): r.get("pending", r.get("value")) for i, r in enumerate(pending["data"]) if isinstance(r, dict)
                }}))
            else:
                unknowns.append("Pending configuration unavailable")
            snapshots = self._read(guest.snapshot.get, list)
            if snapshots["ok"]:
                for snap in snapshots["data"][:100]:
                    if isinstance(snap, dict) and snap.get("name") != "current":
                        try:
                            name = validate_segment(snap["name"])
                            configs.append(("snapshot:" + name, self._read(guest.snapshot(name).config.get, dict)))
                        except (KeyError, ValueError):
                            unknowns.append("Invalid snapshot metadata")
                if len(snapshots["data"]) > 100:
                    unknowns.append("Snapshot inspection bound reached")
            else:
                unknowns.append("Snapshot inventory unavailable")
            for scope, result in configs:
                if not result["ok"]:
                    unknowns.append("Guest configuration unavailable")
                    continue
                for volid in references(result["data"], ids):
                    found[volid].append({"node": guest_node, "vmid": vmid, "kind": kind, "scope": scope})
        if len(guests["data"]) > 1000:
            unknowns.append("Guest inspection bound reached")
        return self._json_fmt({"node": node, "storage": storage, "complete": False,
                               "references": found, "candidates": [{"volid": v, "classification": "unreferenced_in_visible_evidence"}
                               for v, refs in sorted(found.items()) if not refs],
                               "unknowns": sorted(set(unknowns)), "deletion_authorized": False})

    def preflight_guest_deletion(self, node: str, vmid: str, vm_type: str = "qemu") -> list:
        protect_guest(node, vmid, vm_type)
        details = json.loads(self.get_guest_details(node, vmid, vm_type)[0].text)
        dependencies = json.loads(self.get_dependency_inventory()[0].text)
        backup_dependencies = json.loads(self.get_guest_backup_dependencies(node, vmid, vm_type)[0].text)
        blockers, unknowns = [], []
        if not details["complete"]:
            blockers.append("Guest detail evidence is incomplete")
        status = details["status"].get("data", {})
        config = details["config"].get("data", {})
        if status.get("status") != "stopped":
            blockers.append("Guest is not proven stopped")
        if config.get("lock") or config.get("protection") in (1, "1", True):
            blockers.append("Guest is locked or protected")
        if not dependencies["complete"]:
            blockers.append("Dependency inventory is incomplete")
        volumes: list[dict[str, Any]] = []
        for key, value in config.items():
            if re.fullmatch(r"(?:scsi|virtio|sata|ide|unused|mp)[0-9]+|rootfs|efidisk0|tpmstate0|vmstate", key) and isinstance(value, str):
                volume = value.split(",", 1)[0]
                if value.endswith("media=cdrom") or ",media=cdrom," in value or volume == "none":
                    continue
                if ":" not in volume:
                    unknowns.append("Raw device or bind mount needs explicit inspection")
                    continue
                volumes.append({"device": key, "volid": volume, "unused": key.startswith("unused")})
        storage_reports: dict[str, Any] = {}
        for volume_ref in volumes:
            storage = volume_ref["volid"].split(":", 1)[0]
            try:
                validate_segment(storage)
            except ValueError:
                blockers.append("Invalid storage reference")
                continue
            if storage not in storage_reports:
                storage_reports[storage] = {
                    "content": json.loads(self.list_storage_volumes(node, storage)[0].text),
                    "references": json.loads(self.inspect_storage_references(node, storage)[0].text),
                    "backend": self._read(self.proxmox.storage(storage).get, dict),
                }
            refs = storage_reports[storage]["references"].get("references", {}).get(volume_ref["volid"], [])
            if any(str(r["vmid"]) != str(vmid) or r["kind"] != vm_type for r in refs):
                blockers.append("A volume is referenced by another guest")
        # HA and replication explicitly identify their resource. Backup inclusion can be pool/tag/all based.
        for row in dependencies.get("ha", {}).get("data", []):
            if row.get("sid") in {"vm:" + vmid, "ct:" + vmid}:
                blockers.append("Guest has an HA resource")
        for row in dependencies.get("replication", {}).get("data", []):
            if str(row.get("guest", row.get("vmid", ""))) == vmid or str(row.get("id", "")).split("-", 1)[0] == vmid:
                blockers.append("Guest has a replication job")
        for job in backup_dependencies["jobs"]:
            if job["included"] is True:
                blockers.append("Guest is selected by a scheduled backup job (including disabled jobs)")
        unknowns.extend(backup_dependencies["unknowns"])
        unknowns.extend(["Permission-filtered inventories cannot establish complete dependency absence",
                         "Application dependencies and a replacement guest must be verified separately",
                         "ZFS physical allocation, clones, holds and reclaimability require narrow backend inspection"])
        return self._json_fmt({"node": node, "vmid": vmid, "vm_type": vm_type,
                               "guest": details, "dependencies": dependencies, "backup_dependencies": backup_dependencies, "volumes": volumes,
                               "storage": storage_reports, "blockers": sorted(set(blockers)),
                               "unknowns": sorted(set(unknowns)), "safe_to_delete": False,
                               "deletion_authorized": False, "physical_reclaimable_bytes": None,
                               "note": "Read-only evidence collection; never issues an approval or delete request"})
