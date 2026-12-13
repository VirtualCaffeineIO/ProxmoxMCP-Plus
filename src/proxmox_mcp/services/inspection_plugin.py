"""Additive VCIO inspection tools; retain target authorization and policy wrappers."""
from typing import Any, Literal
from .tool_wrappers import RegistryPluginBase


class InspectionToolsPlugin(RegistryPluginBase):
    def register(self, server: Any) -> None:
        @server.tool_registry.tool(description="Read scheduled backup selections for one guest, resolving explicit IDs, all/exclude, node filters and visible pool membership. Unknown or filtered evidence never permits deletion.")
        def get_guest_backup_dependencies(node: str, vmid: str, vm_type: Literal["qemu", "lxc"] = "qemu", target: str | None = None) -> Any:
            return self._wrap_sync(server, "get_guest_backup_dependencies", lambda ts: ts.inspection_tools.get_guest_backup_dependencies)(node=node, vmid=vmid, vm_type=vm_type, target=target)

        @server.tool_registry.tool(description="Read API endpoint version and node status without executing host commands.")
        def get_host_capabilities(node: str, target: str | None = None) -> Any:
            return self._wrap_sync(server, "get_host_capabilities", lambda ts: ts.inspection_tools.get_host_capabilities)(node=node, target=target)

        @server.tool_registry.tool(description="Read the authenticated Proxmox API token's effective privileges at an ACL path. Never returns credentials or modifies ACLs.")
        def get_effective_permissions(path: str = "/", target: str | None = None) -> Any:
            return self._wrap_sync(server, "get_effective_permissions", lambda ts: ts.inspection_tools.get_effective_permissions)(path=path, target=target)

        @server.tool_registry.tool(description="Read guest current/pending configuration, status and snapshots. Redacts secret-bearing fields. Protected management guests are rejected.")
        def get_guest_details(node: str, vmid: str, vm_type: Literal["qemu", "lxc"] = "qemu", target: str | None = None) -> Any:
            return self._wrap_sync(server, "get_guest_details", lambda ts: ts.inspection_tools.get_guest_details)(node=node, vmid=vmid, vm_type=vm_type, target=target)

        @server.tool_registry.tool(description="List storage volumes with backend-provided size/used fields. Does not equate these with physical reclaimable ZFS space.")
        def list_storage_volumes(node: str, storage: str, target: str | None = None) -> Any:
            return self._wrap_sync(server, "list_storage_volumes", lambda ts: ts.inspection_tools.list_storage_volumes)(node=node, storage=storage, target=target)

        @server.tool_registry.tool(description="Read HA resources, replication, scheduled backup jobs and pool inventory. Missing API access produces explicit incomplete evidence.")
        def get_dependency_inventory(target: str | None = None) -> Any:
            return self._wrap_sync(server, "get_dependency_inventory", lambda ts: ts.inspection_tools.get_dependency_inventory)(target=target)

        @server.tool_registry.tool(description="Read visible current, pending and snapshot disk references. Lists unverified orphan candidates only; never authorizes deletion.")
        def inspect_storage_references(node: str, storage: str, target: str | None = None) -> Any:
            return self._wrap_sync(server, "inspect_storage_references", lambda ts: ts.inspection_tools.inspect_storage_references)(node=node, storage=storage, target=target)

        @server.tool_registry.tool(description="Read-only VM/LXC deletion evidence: stopped/protection state, disks, visible references and dependencies. Fails closed on unknown dependencies and never approves deletion.")
        def preflight_guest_deletion(node: str, vmid: str, vm_type: Literal["qemu", "lxc"] = "qemu", target: str | None = None) -> Any:
            return self._wrap_sync(server, "preflight_guest_deletion", lambda ts: ts.inspection_tools.preflight_guest_deletion)(node=node, vmid=vmid, vm_type=vm_type, target=target)
