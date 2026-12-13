"""Recovery evidence tests use fabricated receipts and never contact Proxmox."""
from copy import deepcopy
from unittest.mock import MagicMock

import pytest
from proxmoxer.core import ResourceException

from proxmox_mcp.services.job_recovery import parse_upid, plan_recovery
from proxmox_mcp.services.jobs import JobStore, JobConflictError
from proxmox_mcp.tools.jobs import JobsTools
from test_vcio_inspection import decoded

UPID = "UPID:one:00000001:00000002:00000003:qmstart:100:operator@pam:"


def fixture():
    job = {"job_id": "example-job", "tool_name": "start_vm", "node": "one", "upid": UPID,
           "status": "needs_reconciliation", "metadata": {"vmid": "100", "target": "example"}}
    api = MagicMock()
    api.nodes.return_value.tasks.return_value.status.get.return_value = {
        **parse_upid(UPID), "upid": UPID, "status": "running"}
    return api, job


@pytest.mark.parametrize("state,exitstatus,action", [
    ("running", None, "continue_observation"),
    ("stopped", "OK", "verify_resource_postconditions"),
    ("stopped", "ERROR", "investigate_partial_effects_before_new_operation"),
    ("stopped", None, "obtain_submission_evidence"),
    ("queued", None, "obtain_submission_evidence"),
    ("running", "OK", "obtain_submission_evidence"),
])
def test_remote_state_never_authorizes_replay(state, exitstatus, action):
    api, job = fixture()
    original = deepcopy(job)
    api.nodes.return_value.tasks.return_value.status.get.return_value.update(status=state, exitstatus=exitstatus)
    report = plan_recovery(api, job)
    assert report["identity_verified"] and report["action"] == action
    assert not report["automatic_resubmission_allowed"] and not report["recovery_applied"]
    assert job == original
    assert not any(c[0].endswith(("post", "put", "delete")) for c in api.mock_calls)


@pytest.mark.parametrize("key,value", [("node", "two"), ("type", "qmdestroy"), ("id", "101"),
                                      ("user", "another@pam"), ("starttime", 99), ("upid", "other")])
def test_remote_identity_mismatch_is_blocking(key, value):
    api, job = fixture()
    api.nodes.return_value.tasks.return_value.status.get.return_value[key] = value
    report = plan_recovery(api, job)
    assert not report["identity_verified"] and report["blockers"]


@pytest.mark.parametrize("candidate", [None, "UPID:one:new", "../tasks", UPID.replace(":100:", ":101:"),
                                      UPID.replace("qmstart", "qmdestroy"), UPID.replace(":one:", ":two:"),
                                      UPID.replace("operator@pam", "other@pam")])
def test_bad_receipt_or_missing_identity_never_queries_remote(candidate):
    api, job = fixture()
    if candidate is None:
        job["upid"] = None
    report = plan_recovery(api, job, candidate)
    assert not report["identity_verified"] and not api.mock_calls


def test_protected_receipt_is_rejected_even_without_protected_job_metadata():
    api, job = fixture()
    with pytest.raises(PermissionError):
        plan_recovery(api, job, UPID.replace(":100:", ":987654321:"))
    assert not api.mock_calls


def test_protected_persisted_metadata_rejected_before_remote_read():
    api, job = fixture()
    job["metadata"]["vmid"] = "987654321"
    with pytest.raises(PermissionError):
        plan_recovery(api, job)
    assert not api.mock_calls


@pytest.mark.parametrize("status,code", [(401,"AUTHENTICATION_FAILED"),(403,"API_PERMISSION_DENIED"),
                                       (404,"TASK_UNAVAILABLE"),(501,"UNSUPPORTED_OPERATION")])
def test_api_failures_are_sanitized_and_never_prove_absence(status, code):
    api, job = fixture()
    api.nodes.return_value.tasks.return_value.status.get.side_effect = ResourceException(status,"Error","PRIVATE-ERROR")
    report = plan_recovery(api, job)
    assert report["read_error"] == code and not report["identity_verified"]
    assert "PRIVATE-ERROR" not in str(report)


def test_candidate_does_not_attach_itself_and_wrapper_uses_own_store():
    api, job = fixture()
    candidate = UPID.replace(":00000003:", ":00000004:")
    api.nodes.return_value.tasks.return_value.status.get.return_value.update(upid=candidate, starttime=4)
    store = MagicMock(proxmox=api)
    store.get_job.return_value = job
    report = decoded(JobsTools(store).plan_job_recovery("example-job", candidate))
    assert report["identity_verified"] and report["blockers"]
    store.get_job.assert_called_once_with("example-job")
    assert not store.reconcile_job.called and not store.retry_job.called


@pytest.mark.parametrize("change", ["unsupported", "missing_guest", "missing_remote_identity"])
def test_legacy_or_unsupported_evidence_fails_closed(change):
    api, job = fixture()
    if change == "unsupported":
        job["tool_name"] = "future_operation"
    elif change == "missing_guest":
        job["metadata"].pop("vmid")
    else:
        api.nodes.return_value.tasks.return_value.status.get.return_value = {"status": "stopped", "exitstatus": "OK"}
    assert not plan_recovery(api, job)["identity_verified"]


def test_mcp_cannot_self_attest_no_submission():
    store = MagicMock()
    with pytest.raises(ValueError, match="independent operator"):
        JobsTools(store).reconcile_job("example-job", confirmed_not_submitted=True)
    assert not store.mock_calls


@pytest.mark.parametrize("scenario", ["old_receipt", "wrong_identity", "unavailable", "concurrent_change"])
def test_reconciliation_rejects_unsafe_evidence_and_preserves_job(tmp_path, scenario):
    api, job = fixture()
    with JobStore(api, str(tmp_path / "synthetic.sqlite3"), target_name="example") as store:
        stored = store.register_task(tool_name=job["tool_name"], summary="Synthetic recovery",
                                     node="one", upid=UPID, metadata=job["metadata"])
        with store._write_transaction():
            record = store._load_record_from_db(stored["job_id"])
            record.status = "needs_reconciliation"
            store._save_record(record)
        candidate = UPID.replace(":00000003:", ":00000004:")
        payload = {**parse_upid(candidate), "upid": candidate, "status": "running"}
        if scenario == "old_receipt":
            candidate = UPID
        elif scenario == "wrong_identity":
            payload["id"] = "101"
        elif scenario == "unavailable":
            api.nodes.return_value.tasks.return_value.status.get.side_effect = TimeoutError("private")
        else:
            def concurrent():
                with store._write_transaction():
                    current = store._load_record_from_db(stored["job_id"])
                    current.metadata["concurrent_evidence"] = True
                    store._save_record(current)
                return payload
            api.nodes.return_value.tasks.return_value.status.get.side_effect = concurrent
        api.nodes.return_value.tasks.return_value.status.get.return_value = payload
        with pytest.raises(JobConflictError):
            store.reconcile_job(stored["job_id"], upid=candidate)
        current = store.get_job(stored["job_id"])
        assert current["status"] == "needs_reconciliation" and current["upid"] == UPID
        assert not any(c[0].endswith(("post", "put", "delete")) for c in api.mock_calls)
