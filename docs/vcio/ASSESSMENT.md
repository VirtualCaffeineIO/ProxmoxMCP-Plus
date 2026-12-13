# MCP-only administration capability assessment

Base: public upstream v0.7.8, commit `8653f529fccda3beb61a98a843282ca7c4300d56`. This document describes a generic development design. Deployment-specific findings, private host/resource identifiers, live configuration, permission samples and inventory are deliberately kept outside this repository. Examples and unit-test identities are fictional.

## Existing capabilities and scope

[TOOL-COVERAGE.md](TOOL-COVERAGE.md) lists the public upstream tools. VM/LXC lifecycle, sizing, selected configuration changes, cloud-init, cloning, guest execution, backups/restores, snapshots/rollback, node storage, template/ISO management, native migration preflight and durable job operations already exist. `get_vm_config` and `get_container_config` are real capabilities; the gap is a combined current/pending/snapshot/dependency view, not the complete absence of configuration inspection.

Conditional upstream tools include node command execution, cluster join information and container SSH-key updates. Their absence from a deployment can be a configuration restriction rather than missing implementation. General host shell must remain disabled in the intended architecture. The candidate does not enable it or change existing authentication, TLS, host keys, SSH wrappers, credentials or deletion-token configuration.

Native migration tools operate within a selected API cluster. Moving between standalone API targets needs a distinct, capability-probed remote-migration or verified backup/restore workflow. Identical guest IDs or storage names across standalone targets are not the same resource. A complete operation identity includes canonical target, node, guest kind/ID and verified volume/backend identity.

## Permission assessment

The public source cannot establish a particular deployment's effective API grants. Inventory is permission-filtered, successful endpoints can accept alternative privileges, and tool exposure is not proof of write permission. Query the authenticated token's own `GET /access/permissions` results at exact guest/node/storage/pool/mapping/SDN paths using the candidate permission tool after review. A zero-valued effective grant can mean non-propagating permission rather than denial. Parent-user and privilege-separated token permissions both matter.

No live grant map, role assignment, target configuration or permission sample is published here. Missing effective-permission inspection is a missing MCP tool. Only an observed endpoint denial should be classified as insufficient API permission; absent tools must not trigger broad privilege grants.

| Operation | Candidate privilege / scope to verify against installed schemas |
|---|---|
| Node, interface and hardware reads | `Sys.Audit` at the endpoint's required node/root scope |
| Node logs | `Sys.Syslog` where required |
| Guest configuration/pending/status | `VM.Audit` on managed IDs, excluding management resources |
| Guest-agent reads/commands | `VM.GuestAgent.Audit` / `VM.GuestAgent.Unrestricted`, plus `VM.Audit` for prechecks |
| Guest lifecycle | `VM.PowerMgmt` on managed guests |
| CPU/memory/disk/network/firmware/options changes | Specific `VM.Config.*` privileges for approved fields |
| Create/delete/clone | `VM.Allocate`, source `VM.Clone` where relevant, and separate storage/network allocation rights |
| Backup/restore | `VM.Backup`, applicable destination allocation and `Datastore.AllocateSpace`; confirm each installed endpoint |
| Guest snapshot/rollback | `VM.Snapshot` / `VM.Snapshot.Rollback` as required |
| Migration/replication | `VM.Migrate` / `VM.Replicate` plus destination/storage/network checks |
| Storage/template browse/allocation | `Datastore.Audit`, `Datastore.AllocateSpace`, `Datastore.AllocateTemplate` only for requested operations |
| Pools, mappings and SDN | `Pool.Audit`, `Mapping.Audit`, `SDN.Audit`; write/use privileges only in their separately approved scopes |
| Host maintenance/network/reboot | Separate `Sys.Modify` / `Sys.PowerMgmt` scopes with drain, rollback and recovery checks |

Do not solve inspection gaps by granting Administrator, disabling token privilege separation, adding `Sys.Console` or allowing unrestricted root shell. `Permissions.Modify` belongs only in a separately authorized ACL-administration workflow. Managed-resource exclusions and host-side execution restrictions remain independent of API privileges.

## Storage and dependency gaps

Native content enumeration exposes plugin-dependent volume size/used fields, owner IDs and parent/backing references. A provisioned disk size is not physical reclaimable space. The official storage schema warns that many plugins do not report useful `used` values. Zero used bytes do not prove no allocation. Pool free-space deltas can include concurrent workload changes and asynchronous reclamation.

The candidate reads current, pending, unused and snapshot references and identifies unverified orphan candidates. It never proves an orphan safe to remove. Permission-filtered or protected guest inventories remain incomplete. Shared backend identity needs reliable server/export/pool/dataset/LUN evidence, not matching storage names. Native APIs should be used where fields exist; absent physical ZFS accounting is an unsupported API operation requiring a narrow helper.

ZFS inspection must distinguish volsize, logicalused, used, referenced, usedbydataset, usedbysnapshots, usedbyrefreservation, reservations, clone origin/dependents, holds, bookmarks and deferred destruction. Shared snapshot blocks mean summing individual snapshot usage is not an exact reclaim estimate.

Deletion dependency checks include HA, replication, scheduled backup all/pool/tag/exclusion selections, pool membership, pending state, backing chains, locks, active tasks, hooks and raw-device/bind mounts. An empty explicit backup guest list is not proof of absence. External application, IPAM and DNS dependencies need their owning service or an explicit human attestation. Unknown evidence must stay unknown.

## Restricted execution and protection

Prefer typed native API tools. Where unsupported, use root-owned host helpers with fixed verbs and closed JSON schemas, such as capabilities, ZFS accounting/dependency graph, disk health or thermal telemetry. No arbitrary executable, command string, shell expansion or argv forwarding is accepted. Canonical resource identity, bounded output, host-key verification and audited outcomes are required. Reads and approved mutations use distinct capabilities.

Private runtime settings `VCIO_PROTECTED_GUEST_IDS` and `VCIO_PROTECTED_GUEST_NAMES` supply the management-resource policy. The source contains no deployment identifiers. Missing or malformed policy blocks targeted guest administration. Configured IDs are conservatively reserved across target aliases; protected names, batch selectors and persisted retries are checked. Host-side wrappers and selector-to-ID verification remain necessary defense in depth. Guest audit-only mode does not authorize host shell access or management-resource bypasses.

No host helper was installed, no live configuration was imported and no production workload was modified to build this patch.

## Per-operation deletion authorization

Upstream validates a configured reusable approval token; this is not a complete human approval-request workflow. Existing mandatory deletion-token gates remain untouched. The isolated SQLite prototype is for review only: no request/approve endpoint is exposed and it is not connected to delete tools.

A production broker must authenticate a human independently and bind approval to principal, canonical target/node, guest type/ID, operation, fresh configuration/evidence digest, exact volume identities, force/purge, expiry and single use. An agent may request/status-check approval but must never approve itself or retrieve the reusable token. Human elicitation can be used where supported; a separately authenticated headless operator channel is the fallback, never agent-operated desktop control. Grant consumption precedes irreversible submission; uncertain outcomes require reconciliation, not reuse.

The candidate preflight intentionally always returns `safe_to_delete=false`. It collects evidence but cannot yet prove complete hidden/shared/application/ZFS dependency absence. This is a staged implementation limit, not deletion readiness.

## Recovery and compatibility

Existing tracked jobs, UPIDs, logs, recipes, polling, cancellation and reconciliation are useful foundations. A recovery planner should first inspect task outcome and current resource/config/disk state. Automatically retry only safe idempotent reads. Resize, restore, migration and deletion must not be repeated after an uncertain receipt or timeout. A new destructive submission needs fresh scoped approval after reconciliation; persisted recipes must recheck protected-resource policy.

Support earlier and later PVE9 through per-target version/capability probes, optional-field parsing and sanitized fixtures. Do not infer unsupported endpoints from a 403 or enable features solely from a version string. Missing APIs, filtered data and native standalone/cluster differences must produce explicit incomplete evidence. Mock tests are not proof of installed-version compatibility; Linux canary verification remains required before production deployment.

Troubleshooting playbooks need evidence-backed causes, bounded escalation, stop conditions, rollback checks and post-action verification. Physical repairs may require separately authorized BMC APIs or human work; they cannot be represented as completed Proxmox API operations.

## Assessment deliverables

The 46-item [classified backlog](BACKLOG.md) includes endpoint/transport, privilege and acceptance details. Every gap has a primary classification: missing MCP tool, insufficient API permission, unsupported API operation or configuration restriction. The [implementation plan](IMPLEMENTATION-PLAN.md) separates delivered candidate code from future integration and deployment gates. Private deployment evidence is intentionally not part of these public deliverables.

Primary references: [upstream source](https://github.com/im-xiangda-li/ProxmoxMCP-Plus/tree/v0.7.8), [official permission definitions](https://github.com/proxmox/pve-docs/blob/master/pveum.adoc), [official storage content schema](https://github.com/proxmox/pve-storage/blob/master/src/PVE/API2/Storage/Content.pm), and [Proxmox API viewer](https://pve.proxmox.com/pve-docs/api-viewer/). Current upstream schemas are references, not proof that every field exists on older installed nodes.
