import pytest
from proxmox_mcp.security.protected_resources import enforce_protected_resources, enforce_protected_job


@pytest.mark.parametrize("args", [{"vmid": "987654321"}, {"vmid": 987654321}, {"source_vmid": "0987654321"},
                                 {"target_vmid": "987654321"}, {"selector": "example-node-a:987654321"},
                                 {"selector": "403,example-node-a/management-mcp"}, {"selector": "MANAGEMENT-MCP"},
                                 {"selector": "all"}, {"selector": "*"}, {"target": "alias", "selector": "987654321"}])
def test_aliases_batches_and_ambiguous_targets_cannot_reach_management_guest(args):
    with pytest.raises(PermissionError):
        enforce_protected_resources(args)


def test_approved_workload_ids_are_not_changed():
    enforce_protected_resources({"node": "example-node-c", "vmid": "100"})
    enforce_protected_resources({"selector": "example-node-a:403,example-node-b:301"})


@pytest.mark.parametrize("job", [{"metadata": {"vmid": "987654321"}},
                                {"retry_spec": {"params": {"selector": "example-node-a:987654321"}}}])
def test_persisted_retry_cannot_bypass_protection(job):
    with pytest.raises(PermissionError):
        enforce_protected_job(job)


def test_registry_protection_precedes_optional_client_permissions():
    from proxmox_mcp.services.tool_registry import ToolRegistry, ToolExposurePolicy
    registry = ToolRegistry(None, ToolExposurePolicy())
    with pytest.raises(PermissionError):
        registry._authorize("get_container_config", {"node": "example-node-a", "vmid": "987654321"})


def test_missing_runtime_protection_fails_closed(monkeypatch):
    monkeypatch.delenv("VCIO_PROTECTED_GUEST_IDS")
    with pytest.raises(PermissionError, match="not configured"):
        enforce_protected_resources({"vmid": "100"})
    enforce_protected_resources({"node": "example-node"})


def test_malformed_runtime_protection_fails_closed(monkeypatch):
    monkeypatch.setenv("VCIO_PROTECTED_GUEST_IDS", "not-an-id")
    with pytest.raises(PermissionError, match="not configured"):
        enforce_protected_resources({"selector": "100"})
