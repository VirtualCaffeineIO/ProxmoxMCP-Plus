"""Read-only recovery evidence. Never retries, attaches, cancels or approves a task."""
from __future__ import annotations

import re
from typing import Any

from proxmox_mcp.security.protected_resources import enforce_protected_job, enforce_protected_resources


# Deliberately bounded: unsupported operations require operator investigation.
TASK_TYPES = {
    "start_vm": {"qmstart"}, "stop_vm": {"qmstop", "qmshutdown"},
    "shutdown_vm": {"qmshutdown"}, "delete_vm": {"qmdestroy"},
    "start_container": {"vzstart"}, "stop_container": {"vzstop", "vzshutdown"},
    "restart_container": {"vzreboot"}, "delete_container": {"vzdestroy"},
    "create_vm": {"qmcreate"}, "create_container": {"vzcreate"},
    "migrate_vm": {"qmigrate"}, "migrate_container": {"vzmigrate"},
    "restore_backup": {"qmrestore", "vzrestore"},
}


def parse_upid(value: Any) -> dict[str, Any]:
    if not isinstance(value, str) or len(value) > 512:
        raise ValueError("Malformed task receipt")
    parts = value.split(":")
    if (len(parts) != 9 or parts[0] != "UPID" or parts[8] != ""
            or not re.fullmatch(r"[A-Za-z0-9_-]+", parts[1])
            or any(not re.fullmatch(r"[A-Fa-f0-9]{1,16}", p) for p in parts[2:5])
            or not re.fullmatch(r"[a-z][a-z0-9_-]*", parts[5])
            or not re.fullmatch(r"[1-9][0-9]{0,8}", parts[6])
            or not re.fullmatch(r"[A-Za-z0-9_.@!+-]+", parts[7])):
        raise ValueError("Malformed or unsupported task receipt")
    return {"node": parts[1], "type": parts[5], "id": parts[6],
            "user": parts[7], "starttime": int(parts[4], 16)}


def plan_recovery(api: Any, job: dict[str, Any], candidate_upid: str | None = None) -> dict[str, Any]:
    enforce_protected_job(job)
    report: dict[str, Any] = {
        "job_id": job["job_id"], "target": job.get("metadata", {}).get("target"),
        "node": job.get("node"), "stored_status": job.get("status"),
        "action": "obtain_submission_evidence", "identity_verified": False,
        "automatic_resubmission_allowed": False, "deletion_authorized": False,
        "recovery_applied": False, "blockers": [],
    }
    try:
        original = parse_upid(job.get("upid"))
        observed_upid = candidate_upid if candidate_upid is not None else job["upid"]
        receipt = parse_upid(observed_upid)
        enforce_protected_resources({"vmid": receipt["id"]})
        expected_id = str(job.get("metadata", {}).get("vmid", ""))
        allowed = TASK_TYPES.get(str(job.get("tool_name") or ""), set())
        if (original["node"] != job.get("node") or receipt["node"] != original["node"]
                or receipt["type"] not in allowed or original["type"] not in allowed
                or receipt["id"] != expected_id or original["id"] != expected_id
                or receipt["user"] != original["user"]
                or receipt["starttime"] < original["starttime"]):
            report["blockers"].append("Stored operation, guest, node or task principal does not match the receipt")
            return report
    except ValueError:
        report["blockers"].append("Missing, malformed or unsupported task identity; no remote task read was attempted")
        return report

    try:
        payload = api.nodes(receipt["node"]).tasks(observed_upid).status.get()
        if isinstance(payload, dict) and set(payload) == {"data"}:
            payload = payload["data"]
        if (not isinstance(payload, dict) or payload.get("upid") != observed_upid
                or any(str(payload.get(k)) != str(v) for k, v in receipt.items())):
            report["blockers"].append("Remote task identity is incomplete or mismatched")
            return report
    except Exception as exc:
        status_code = getattr(exc, "status_code", None)
        code = status_code if isinstance(status_code, int) else 0
        report["read_error"] = {401: "AUTHENTICATION_FAILED", 403: "API_PERMISSION_DENIED",
                                404: "TASK_UNAVAILABLE", 501: "UNSUPPORTED_OPERATION"}.get(code, "READ_FAILED")
        report["blockers"].append("Remote task evidence unavailable; absence does not prove no submission")
        return report

    report["identity_verified"] = True
    report["remote_status"] = payload.get("status")
    report["remote_exit_success"] = payload.get("exitstatus") == "OK"
    if payload.get("status") == "running" and not payload.get("exitstatus"):
        report["action"] = "continue_observation"
    elif payload.get("status") == "stopped" and payload.get("exitstatus") == "OK":
        report["action"] = "verify_resource_postconditions"
    elif payload.get("status") == "stopped" and payload.get("exitstatus"):
        report["action"] = "investigate_partial_effects_before_new_operation"
    else:
        report["blockers"].append("Ambiguous remote state or missing terminal exit status")
    if candidate_upid is not None:
        report["blockers"].append("Candidate task correlation requires operator review; no task was attached")
    report["next_step"] = "Recheck resource identity, locks, dependencies and desired state; any destructive new attempt needs fresh preflight and approval"
    return report
