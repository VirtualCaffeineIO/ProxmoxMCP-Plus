# Development backlog

Every gap has one primary classification: missing MCP tool, insufficient API permission, unsupported API operation, or configuration restriction. Privileges are proposals to verify against each installed endpoint, not grants already applied.

| ID | Priority | Area / gap | Classification | Status |
|---|---|---|---|---|
| VCIO-001 | P0 | deployment: Protected deployed source cannot be diffed by the agent | configuration restriction | backlog |
| VCIO-002 | P0 | permissions: Effective authenticated API permission inspection | missing MCP tool | candidate implemented; not deployed |
| VCIO-003 | P0 | compatibility: Per-target version and capability discovery | missing MCP tool | candidate implemented; not deployed |
| VCIO-004 | P0 | configuration: Guest current, pending and snapshot configuration evidence | missing MCP tool | candidate implemented; not deployed |
| VCIO-005 | P0 | storage: Storage volume inventory with plugin-specific usage semantics | missing MCP tool | candidate implemented; not deployed |
| VCIO-006 | P0 | dependencies: HA resources, replication jobs, scheduled backups and pools | missing MCP tool | candidate implemented; not deployed |
| VCIO-007 | P0 | deletion: Fail-closed guest deletion preflight evidence | missing MCP tool | candidate implemented; not deployed |
| VCIO-008 | P0 | storage: Orphan candidates include current, pending, unused and snapshot disk references | missing MCP tool | candidate implemented; not deployed |
| VCIO-009 | P0 | approval: Human per-operation request/approve/consume workflow | missing MCP tool | review-stage prototype; not connected to deletion tools |
| VCIO-010 | P0 | approval: Static reusable approval token is not a per-operation grant | configuration restriction | backlog |
| VCIO-011 | P0 | protection: protected management guest exclusion must survive alias, batch, retry and discovery paths | configuration restriction | partial candidate guard; deployed wrapper overlay still requires private review |
| VCIO-012 | P0 | permissions: Guest-agent execution requires both audit and guest-agent privileges at its scoped resource | insufficient API permission | verify per deployment; no live permission claims published |
| VCIO-013 | P0 | recovery: Safe recovery plans after uncertain task submission | missing MCP tool | partial candidate: recovery evidence and strict reconciliation; no automatic replay |
| VCIO-014 | P1 | storage: ZFS zvol physical allocation and snapshot accounting | unsupported API operation | backlog |
| VCIO-015 | P1 | storage: ZFS clone origins, snapshot holds, bookmarks and deferred destruction | unsupported API operation | backlog |
| VCIO-016 | P1 | storage: Shared storage backend identity across standalone targets | missing MCP tool | backlog |
| VCIO-017 | P1 | dependencies: Complete reference graph despite filtered inventories | configuration restriction | backlog |
| VCIO-018 | P1 | configuration: Disk attachments, detach/unused and exact volume ownership inspection | missing MCP tool | backlog |
| VCIO-019 | P1 | backup: Backup catalog verification, protection and completion status | missing MCP tool | backlog |
| VCIO-020 | P1 | backup: Restore validation and isolated restore test orchestration | missing MCP tool | backlog |
| VCIO-021 | P1 | migration: Migration across three standalone Proxmox targets | missing MCP tool | backlog |
| VCIO-022 | P1 | migration: CPU, passthrough, mapped resource and network compatibility | missing MCP tool | backlog |
| VCIO-023 | P1 | network: Read full interface, bond, VLAN, bridge and pending network config | missing MCP tool | backlog |
| VCIO-024 | P1 | network: Transactional network changes and timed rollback | missing MCP tool | backlog |
| VCIO-025 | P1 | network: Firewall/SDN inventory and scoped rule changes | missing MCP tool | backlog |
| VCIO-026 | P1 | hardware: PCI/GPU inventory, IOMMU groups and resource mappings | missing MCP tool | backlog |
| VCIO-027 | P1 | hardware: GPU, thermal/fan and per-process workload telemetry | unsupported API operation | backlog |
| VCIO-028 | P1 | hardware: Disk SMART/NVMe health and ZFS pool topology inspection | missing MCP tool | backlog |
| VCIO-029 | P1 | maintenance: Package/reboot-required/service inspection | missing MCP tool | backlog |
| VCIO-030 | P1 | maintenance: Maintenance planner with workload drain and scheduled windows | missing MCP tool | backlog |
| VCIO-031 | P1 | maintenance: Snapshot retention plans with clone/hold and backup dependencies | missing MCP tool | backlog |
| VCIO-032 | P1 | recovery: Job dispatch crash receipt and multi-process idempotency | missing MCP tool | backlog |
| VCIO-033 | P1 | security: Secret-safe persistent audit events and approval provenance | missing MCP tool | backlog |
| VCIO-034 | P1 | security: Restrict helper operations independently of audit_only guest mode | configuration restriction | backlog |
| VCIO-035 | P2 | storage: Managed dataset, quota, reservation and compression changes | missing MCP tool | backlog |
| VCIO-036 | P2 | storage: Thin-pool metadata, discard/TRIM and actual physical recovery | unsupported API operation | backlog |
| VCIO-037 | P2 | network: IPAM/DHCP/DNS and external routing dependencies | unsupported API operation | backlog |
| VCIO-038 | P2 | hardware: BMC/firmware/cooling and physical repairs | unsupported API operation | backlog |
| VCIO-039 | P2 | configuration: Typed generic guest configuration diff and validation | missing MCP tool | backlog |
| VCIO-040 | P2 | permissions: Per-operation permission preflight and least-privilege role proposal | missing MCP tool | backlog |
| VCIO-041 | P2 | permissions: Role/ACL administration needs a separate identity and approval domain | configuration restriction | backlog |
| VCIO-042 | P2 | recovery: Troubleshooting playbooks with bounded diagnostic escalation | missing MCP tool | backlog |
| VCIO-043 | P2 | compatibility: Versioned read/write schema and unsupported-field matrix | missing MCP tool | backlog |
| VCIO-044 | P2 | approval: Protected backup/snapshot/dataset deletion uses distinct approval scopes | missing MCP tool | backlog |
| VCIO-045 | P2 | delivery: Private deployed-source overlays and release promotion | configuration restriction | backlog |
| VCIO-046 | P2 | delivery: CI compatibility and secret scanning for a permanent fork | missing MCP tool | backlog |
| VCIO-047 | P0 | dependencies: Scheduled backup selection resolver and positive pool membership | missing MCP tool | candidate implemented; not deployed; nested pools and unsupported tag selectors remain unknown |

Full endpoint/transport, privilege and acceptance details are in [BACKLOG.json](BACKLOG.json). No pending gap is silently classified as an API permission failure without evidence.
