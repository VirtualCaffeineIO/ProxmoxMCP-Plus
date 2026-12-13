# Implementation and review plan

## Delivered in this candidate

Nine additive read-only MCP tools: get_host_capabilities, get_effective_permissions, get_guest_details, list_storage_volumes, get_dependency_inventory, inspect_storage_references, preflight_guest_deletion, get_guest_backup_dependencies and plan_job_recovery. They use target-aware wrappers and read-only annotations, retain client permissions, redact secret-bearing configuration fields and distinguish missing evidence from empty results. Existing authentication/TLS/SSH/command/deletion-token configuration is not rewritten.

A runtime-configured management-resource guard rejects protected guest IDs/names, ambiguous all/wildcard selectors and protected persisted retry metadata/recipes. Production identifiers are not source constants. The private deployment must supply both VCIO_PROTECTED_GUEST_IDS and VCIO_PROTECTED_GUEST_NAMES; if missing or malformed, targeted guest administration fails closed. Configured IDs are conservatively protected across target aliases. This is a documented fork behavior change: preserve existing deployment protections and map private identifiers through the operator-controlled runtime configuration. Protected guests are not fetched during nested reference inspection. This does not replace host-side wrappers or port an unseen deployment customization automatically.

Evidence-assisted task recovery and stricter reconciliation are described in [JOB-RECOVERY.md](JOB-RECOVERY.md). No-submission self-attestation through MCP is rejected; no automatic replay is enabled.

An isolated one-use deletion approval store is included for security review. It validates full plan bindings, independent operator authorization, expiry and atomic single consumption. No request/approve endpoint is exposed and it is not used by delete_vm/delete_container. Current mandatory token gates remain unchanged. A pending request never implies approval.

## Phase 0 — provenance and protection

Keep upstream remote and v0.7.8 provenance; maintain vcio/main as the fork baseline and review changes on separate branches. Do not import a live config or database. Obtain an operator-provided sanitized deployment diff/commit, including protected-resource behavior, per-target SSH and forced wrappers. Reconcile it with this candidate outside protected management guest. Preserve every existing credential, TLS/audit setting and mandatory deletion-token gate. Audit inherited release workflows before enabling publication; no production auto-updater is introduced.

Exit: reviewed source overlay, canonical target identities, tested protected management guest exclusions, no secrets in Git, and no generic host command tool exposed.

## Phase 1 — native read-only inspection

Review/merge the nine additive tools and tests. Explicitly add only their names to the deployment's client/tool allowlists where needed; this is a review item, not a change the agent applied. Package a pinned canary image through the operator's existing deployment process. The agent must not administer protected management guest to install it.

Run authenticated read-only tests against each target: exact version, effective privileges at node/managed guest/storage/pool/mapping/SDN paths, current/pending/snapshot evidence and dependency endpoint support. A 403 is a permission finding, while 404/501 needs endpoint/resource/version diagnosis. Do not silently fall back to host execution on 403. Capture no secret values in CI or artifacts. Keep current workflows operational while testing.

Exit: per-target version/capability/permission matrix and read-only reference reports. This phase alone is insufficient for safe deletion.

## Phase 2 — complete evidence and per-operation approval

The candidate now resolves explicit backup guest lists, all/exclude selections, node filters and positive pool membership through native GET requests. Finish unsupported tag/nested-pool selection handling only after capability validation; filtered or absent pool evidence remains unknown. Verify backend GUID/export identities and add bounded graph caching. Add typed host ZFS/hardware inspection only where native endpoints lack necessary data; operator installs and validates any root-owned helper, preserving existing keys and wrapper restrictions. Treat protected/hidden guests and external application dependencies as unresolved unless supplied through an explicit trusted evidence channel.

Integrate the independently authenticated approval broker. Scope every request to the exact preflight plan and authenticated caller. Do not let the agent approve itself, read the static approval token or reuse approvals after expiry/consumption/config change. Preserve mandatory VM/LXC deletion authorization while migrating: the new component is additive until a separately reviewed transition proves equivalent or stronger protection. Recheck fresh plan and resource identity immediately before submission; document native API TOCTOU limits and reject concurrent config changes when possible.

Exit: complete safe-deletion evidence, human approval request/status workflow, protected-resource and concurrency tests, native deletion task receipt/reconciliation and measured post-delete verification. Test against disposable resources under separately explicit authorization; do not use existing production resources or a managed guest for testing by default.

## Phase 3 — maintenance, backup, migration and recovery

Implement per-operation native preflights and exact permission checks; add cross-target migration as a distinct workflow. Preserve edition/minor-specific feature checks and passthrough ownership. Add recovery planning, receipt reconciliation, retained audit provenance and idempotent read retries. Destructive retries remain fresh operations with new approval, not an unattended retry loop. Network changes need recovery-channel and rollback guarantees; host maintenance needs drain and reboot checks.

Exit: bounded, auditable playbooks that verify outcomes and stop on unknown state. No mutation is performed merely to discover whether a permission exists.

## Compatibility matrix and validation

Target the reported earlier PVE9 node and later PVE9 nodes separately. Do not guess exact installed versions. Optional API fields remain optional; unknown used bytes remain unknown. Exercise 403, 404/501, empty and malformed responses, missing pending metadata, filtered inventories, snapshots, unused disks, raw devices, same-named volumes on different hosts and protected guests. Native endpoints on standalone hosts may return unavailable HA/cluster state: report this, do not invent an empty dependency list.

Run focused tests, the full upstream suite, Ruff and manifest/discovery/target-dispatch contracts. Add per-node sanitized response fixtures after approved read-only canary deployment; mocked tests are not proof of live older/newer compatibility. Linux CI remains required because local review tests ran on Windows/Python3.15 while production is Linux. Do not broaden production privileges or disable TLS/audit to make a fixture pass.

Before rollout, verify backups of MCP code/config using the operator's existing protected process, retain the previous image digest and database compatibility, and stage a rollback. The operator's deployment preserves existing services/config and the agent verifies through MCP discovery and native read tools afterwards.

## Remaining limits

This candidate is not a complete administrative platform: ZFS helpers, complete dependency proofs, human approval transport, the live permission matrix, automated recovery planner and cross-target orchestration remain backlog items. The full deployed customization has not been obtained, no production changes were applied, and no deletion was attempted in this development task. See [BACKLOG.md](BACKLOG.md) for all classified gaps.
