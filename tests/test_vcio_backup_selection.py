"""Synthetic dependency evidence: no deployment identifiers or live API access."""
import pytest
from proxmoxer.core import ResourceException

from proxmox_mcp.tools.backup_selection import selection
from proxmox_mcp.tools.inspection import InspectionTools
from test_vcio_inspection import decoded, fixture_api


@pytest.mark.parametrize("job,included,enabled", [
    ({"vmid": "100,101"}, True, True),
    ({"vmid": "100\x00101"}, True, True),
    ({"vmid": "101;102"}, False, True),
    ({"vmid": "100 101", "enabled": "0"}, True, False),
    ({"all": 1}, True, True),
    ({"all": "1", "exclude": "100,101"}, False, True),
    ({"exclude": "101"}, True, True),
    ({"all": 1, "node": "two"}, False, True),
    ({"all": True, "node": "one"}, True, True),
    ({"all": 1, "exclude-path": ["/100"]}, True, True),
    ({"pool": "example"}, None, True),
    ({}, None, True),
])
def test_native_selection_semantics(job, included, enabled):
    result = selection(job, "one", "100")
    assert result["included"] is included
    assert result["enabled"] is enabled


@pytest.mark.parametrize("job", [
    {"vmid": "100", "all": 1}, {"vmid": "100", "pool": "example"},
    {"vmid": "100", "exclude": "101"}, {"pool": "example", "all": 1},
    {"pool": "example", "exclude": "100"}, {"vmid": "100-102"},
    {"vmid": [100]}, {"exclude": None}, {"vmid": ""},
    {"all": 2}, {"all": 1.0}, {"enabled": "false", "all": 1},
    {"all": 1, "tags": "important"}, {"all": 1, "node": "../one"},
])
def test_ambiguous_or_future_selectors_remain_unknown(job):
    assert selection(job, "one", "100")["included"] is None


def test_pool_positive_evidence_only_and_cached_reads():
    api = fixture_api()
    api.cluster.backup.get.return_value = [{"id": "job-a", "pool": "example"}, {"id": "job-b", "pool": "example"}]
    api.pools.return_value.get.return_value = {"members": [{"vmid": 100, "node": "one", "type": "qemu"}]}
    report = decoded(InspectionTools(api).get_guest_backup_dependencies("one", "100"))
    assert all(j["included"] is True for j in report["jobs"])
    assert report["selection_resolution_complete"] and not report["complete"]
    api.pools.return_value.get.assert_called_once_with()
    assert not any(c[0].endswith(("post", "put", "delete")) for c in api.mock_calls)
    assert not api.nodes.return_value.qemu.return_value.config.get.called


@pytest.mark.parametrize("members", [[], None, [None], [{"vmid": 100, "node": "two", "type": "qemu"}],
                                      [{"vmid": 100, "node": "one", "type": "lxc"}]])
def test_filtered_or_malformed_pool_absence_is_not_negative_proof(members):
    api = fixture_api()
    api.cluster.backup.get.return_value = [{"pool": "example"}]
    api.pools.return_value.get.return_value = {"members": members}
    report = decoded(InspectionTools(api).get_guest_backup_dependencies("one", "100"))
    assert report["jobs"][0]["included"] is None
    assert not report["selection_resolution_complete"]


@pytest.mark.parametrize("status", [403, 404, 501])
def test_pool_endpoint_failure_is_explicit_and_sanitized(status):
    api = fixture_api()
    api.cluster.backup.get.return_value = [{"pool": "example"}]
    api.pools.return_value.get.side_effect = ResourceException(status, "Error", "TEST-SENSITIVE-ERROR")
    report = decoded(InspectionTools(api).get_guest_backup_dependencies("one", "100"))
    assert report["pool_reads"]["example"]["ok"] is False
    assert report["jobs"][0]["included"] is None
    assert "TEST-SENSITIVE-ERROR" not in str(report)


def test_inventory_denial_and_guest_status_failure_are_not_empty_success():
    api = fixture_api()
    api.cluster.backup.get.side_effect = ResourceException(403, "Forbidden", "private")
    report = decoded(InspectionTools(api).get_guest_backup_dependencies("one", "100"))
    assert not report["selection_resolution_complete"] and not report["inventory"]["ok"]
    api.cluster.backup.get.side_effect = None
    api.cluster.backup.get.return_value = [{"vmid": "100"}]
    api.nodes.return_value.qemu.return_value.status.current.get.return_value = {}
    report = decoded(InspectionTools(api).get_guest_backup_dependencies("one", "100"))
    assert report["jobs"][0]["included"] is None


def test_protected_guest_rejected_before_any_api_call():
    api = fixture_api()
    with pytest.raises(PermissionError):
        InspectionTools(api).get_guest_backup_dependencies("one", "987654321", "lxc")
    assert not api.mock_calls


def test_preflight_blocks_disabled_backup_dependency_without_approving_deletion():
    api = fixture_api()
    api.cluster.backup.get.return_value = [{"id": "job-a", "vmid": "100", "enabled": 0}]
    report = decoded(InspectionTools(api).preflight_guest_deletion("one", "100"))
    assert any("scheduled backup" in b for b in report["blockers"])
    assert not report["safe_to_delete"] and not report["deletion_authorized"]


def test_bounds_and_invalid_pool_never_expand_to_arbitrary_paths():
    api = fixture_api()
    api.cluster.backup.get.return_value = [{"pool": "../private"}] * 1001
    report = decoded(InspectionTools(api).get_guest_backup_dependencies("one", "100"))
    assert len(report["jobs"]) == 1000
    assert not report["selection_resolution_complete"]
    assert not api.pools.called
