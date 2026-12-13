import json
from unittest.mock import MagicMock

import pytest
from proxmoxer.core import ResourceException

from proxmox_mcp.tools.inspection import InspectionTools, protect_guest, redact, references


def decoded(value):
    return json.loads(value[0].text)


def fixture_api():
    api = MagicMock()
    guest = api.nodes.return_value.qemu.return_value
    guest.config.get.return_value = {"scsi0": "local:vm-100-disk-0,size=64G", "cipassword": "TEST-ONLY-SECRET"}
    guest.pending.get.return_value = []
    guest.status.current.get.return_value = {"status": "stopped"}
    guest.snapshot.get.return_value = [{"name": "current"}]
    api.cluster.resources.get.return_value = [{"type": "qemu", "node": "one", "vmid": 100}]
    api.nodes.return_value.storage.return_value.content.get.return_value = [{"volid": "local:vm-100-disk-0", "size": 64 * 1024**3, "used": 0}]
    api.storage.return_value.get.return_value = {"type": "zfspool", "pool": "pool", "shared": 0}
    for endpoint in (api.cluster.ha.resources, api.cluster.replication, api.cluster.backup, api.pools):
        endpoint.get.return_value = []
    return api


def test_details_are_read_only_redacted_and_version_tolerant():
    api = fixture_api()
    value = decoded(InspectionTools(api).get_guest_details("one", "100"))
    assert value["complete"]
    assert value["config"]["data"]["cipassword"] == "[REDACTED]"
    assert not any(c[0].endswith(("post", "put", "delete")) for c in api.mock_calls)


@pytest.mark.parametrize("kind", ["qemu", "lxc"])
def test_protected_guest_is_rejected_before_api_access(kind):
    api = fixture_api()
    with pytest.raises(PermissionError):
        InspectionTools(api).preflight_guest_deletion("example-node-a", "987654321", kind)
    assert not api.mock_calls


def test_permission_denial_cannot_become_empty_success():
    api = fixture_api()
    api.cluster.replication.get.side_effect = ResourceException(403, "Forbidden", "sensitive backend error")
    report = decoded(InspectionTools(api).get_dependency_inventory())
    assert not report["complete"]
    assert report["replication"]["code"] == "API_PERMISSION_DENIED"
    assert "sensitive backend" not in str(report)


def test_zero_used_is_not_reclaimable_space():
    report = decoded(InspectionTools(fixture_api()).list_storage_volumes("one", "local"))
    assert report["volumes"]["data"][0]["used"] == 0
    assert report["physical_reclaimable_bytes"] is None


def test_old_api_endpoint_absence_is_explicit():
    api = fixture_api()
    api.nodes.return_value.qemu.return_value.pending.get.side_effect = ResourceException(501, "Unsupported", "detail")
    report = decoded(InspectionTools(api).get_guest_details("one", "100"))
    assert not report["complete"]
    assert report["pending"]["code"] == "UNSUPPORTED_OPERATION"


def test_unused_and_snapshot_state_references_count():
    assert references({"unused0": "local:vm-100-disk-0", "vmstate": "local:vm-100-state-snap,size=1G"},
                      {"local:vm-100-disk-0", "local:vm-100-state-snap"}) == {"local:vm-100-disk-0", "local:vm-100-state-snap"}


def test_orphan_candidates_never_prove_absence_of_hidden_dependencies():
    api = fixture_api()
    api.cluster.resources.get.return_value = []
    report = decoded(InspectionTools(api).inspect_storage_references("one", "local"))
    assert report["candidates"]
    assert not report["complete"] and not report["deletion_authorized"]


def test_other_node_identical_volume_ids_are_not_conflated():
    api = fixture_api()
    api.cluster.resources.get.return_value = [{"type": "qemu", "node": "two", "vmid": 100}]
    report = decoded(InspectionTools(api).inspect_storage_references("one", "local"))
    assert report["references"]["local:vm-100-disk-0"] == []
    assert not api.nodes.return_value.qemu.called


def test_preflight_stays_closed_for_unresolved_application_and_zfs_evidence():
    api = fixture_api()
    report = decoded(InspectionTools(api).preflight_guest_deletion("one", "100"))
    assert not report["safe_to_delete"] and not report["deletion_authorized"]
    assert report["physical_reclaimable_bytes"] is None
    assert report["volumes"][0]["volid"] == "local:vm-100-disk-0"
    assert not any(c[0].endswith(("post", "put", "delete")) for c in api.mock_calls)


def test_missing_dependency_blocks_preflight():
    api = fixture_api()
    api.cluster.ha.resources.get.side_effect = ResourceException(403, "Forbidden", "detail")
    report = decoded(InspectionTools(api).preflight_guest_deletion("one", "100"))
    assert "Dependency inventory is incomplete" in report["blockers"]


def test_acl_zero_grant_is_preserved():
    api = fixture_api()
    api.access.permissions.get.return_value = {"/vms/100": {"VM.Audit": 0}}
    report = decoded(InspectionTools(api).get_effective_permissions("/vms/100"))
    assert report["permissions"]["data"]["/vms/100"]["VM.Audit"] == 0


@pytest.mark.parametrize("path", ["/../priv", "/vms/1?userid=root", "//vms", "/vms/100\n"])
def test_acl_path_rejects_ambiguous_inputs(path):
    with pytest.raises(ValueError):
        InspectionTools(fixture_api()).get_effective_permissions(path)


def test_nested_secrets_are_redacted():
    assert redact({"a": [{"api_token": "TEST-ONLY", "lxc.environment": "TEST-ONLY"}]}) == {"a": [{"api_token": "[REDACTED]", "lxc.environment": "[REDACTED]"}]}


def test_guest_identifiers_are_validated():
    with pytest.raises(ValueError):
        protect_guest("../one", "100", "qemu")


def test_malformed_list_does_not_become_successful_empty_inventory():
    api = fixture_api()
    api.cluster.ha.resources.get.return_value = [None]
    report = decoded(InspectionTools(api).get_dependency_inventory())
    assert not report["complete"]
    assert report["ha"]["code"] == "MALFORMED_RESPONSE"


def test_protected_guest_is_not_read_inside_reference_graph():
    api = fixture_api()
    api.cluster.resources.get.return_value = [{"type": "lxc", "node": "example-node-a", "vmid": 987654321}]
    report = decoded(InspectionTools(api).inspect_storage_references("example-node-a", "local"))
    assert not api.nodes.return_value.lxc.called
    assert not report["complete"]


def test_new_tools_preserve_explicit_target_dispatch():
    from types import SimpleNamespace
    from proxmox_mcp.services.inspection_plugin import InspectionToolsPlugin
    registered = {}
    def register(**kwargs):
        def decorate(fn):
            registered[fn.__name__] = fn
            return fn
        return decorate
    plugin = InspectionToolsPlugin()
    plugin._wrap_sync = MagicMock(return_value=lambda **kwargs: kwargs)
    plugin.register(SimpleNamespace(tool_registry=SimpleNamespace(tool=register)))
    assert registered["get_guest_details"]("one", "100", "qemu", "target-a") == {
        "node": "one", "vmid": "100", "vm_type": "qemu", "target": "target-a"}
    assert len(registered) == 8
    assert plugin._wrap_sync.call_args.args[1] == "get_guest_details"
    assert registered["get_guest_backup_dependencies"]("one", "100", "lxc", "target-b") == {
        "node": "one", "vmid": "100", "vm_type": "lxc", "target": "target-b"}
    assert plugin._wrap_sync.call_args.args[1] == "get_guest_backup_dependencies"
