from concurrent.futures import ThreadPoolExecutor

import pytest
from proxmox_mcp.security.deletion_approval import DeletionApprovalStore, plan_digest


def plan(**changes):
    return {"target": "one", "node": "one", "vmid": "100", "operation": "delete_vm",
            "config_digest": "observed-config", "volumes": ["one:local:vm-100-disk-0"],
            "force": False, "purge": False, **changes}


def test_request_is_not_approval_and_operator_is_independent(tmp_path):
    store = DeletionApprovalStore(tmp_path / "approvals.db")
    key = store.request(plan(), "agent")
    assert not store.consume(key, plan(), "agent")
    with pytest.raises(PermissionError):
        store.approve(key, "agent")


@pytest.mark.parametrize("change", [{"node": "three"}, {"target": "three"}, {"vmid": "101"},
                                  {"operation": "delete_container"}, {"force": True}, {"purge": True},
                                  {"config_digest": "changed"}, {"volumes": ["other:volume"]}])
def test_grant_cannot_be_retargeted(tmp_path, change):
    store = DeletionApprovalStore(tmp_path / "approvals.db", can_approve=lambda p: p == "operator")
    key = store.request(plan(), "agent")
    assert store.approve(key, "operator")
    assert not store.consume(key, plan(**change), "agent")
    assert not store.consume(key, plan(), "other-agent")
    assert store.consume(key, plan(), "agent")
    assert not store.consume(key, plan(), "agent")


def test_expired_grant_is_not_usable(tmp_path):
    clock = [0]
    store = DeletionApprovalStore(tmp_path / "approvals.db", can_approve=lambda p: True, clock=lambda: clock[0])
    key = store.request(plan(), "agent", ttl_seconds=10)
    assert store.approve(key, "operator")
    clock[0] = 10
    assert not store.consume(key, plan(), "agent")


def test_concurrent_consumption_has_one_winner(tmp_path):
    path = tmp_path / "approvals.db"
    store = DeletionApprovalStore(path, can_approve=lambda p: True)
    key = store.request(plan(), "agent")
    assert store.approve(key, "operator")
    def consume(_):
        return DeletionApprovalStore(path).consume(key, plan(), "agent")
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert sum(pool.map(consume, range(8))) == 1


def test_protected_ct_cannot_be_requested(tmp_path):
    store = DeletionApprovalStore(tmp_path / "approvals.db")
    with pytest.raises(PermissionError):
        store.request(plan(target="example-node-a", node="example-node-a", vmid="987654321", operation="delete_container"), "agent")


def test_no_implicit_force_or_purge():
    incomplete = plan()
    del incomplete["purge"]
    with pytest.raises(ValueError):
        plan_digest(incomplete)
