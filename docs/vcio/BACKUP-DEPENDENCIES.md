# Scheduled backup dependency evidence

The review candidate adds `get_guest_backup_dependencies(node, vmid, vm_type, target)` and includes its results in `preflight_guest_deletion`. It submits native GET requests only. No guest commands, host helpers or mutations are used.

The tool rejects protected management guests before any API call, verifies that the requested guest status can be read, then evaluates visible scheduled jobs. Explicit guest lists, all/exclude selections, node restrictions and confirmed pool membership are supported. Disabled jobs are reported with `enabled: false` and remain preflight dependencies, since they can represent retained operational intent. File-level `exclude-path` settings do not exclude a guest.

Pool reads use the legacy single-pool endpoint supported by the targeted API family. Nested pool identifiers remain unknown rather than being interpolated as URL path segments. A missing member is also unknown, not proof of non-membership. Unsupported tag selectors, conflicting selection fields, malformed responses, permission failures and the 1,000-job inspection limit produce incomplete evidence. Pool reads are cached only within one invocation.

`selection_resolution_complete` describes resolution of the visible jobs only. Overall `complete`, `safe_to_delete` and `deletion_authorized` never become true as a result of this tool. External dependencies, hidden resources, backend identity, ZFS clone/hold accounting and physical reclaimability remain separate unresolved checks. Reads are not an atomic snapshot: fresh identity/configuration evidence must be reconciled before any future approval or mutation workflow.

Proposed minimum API scope: `VM.Audit` on the inspected guest, `Sys.Audit` at `/` for scheduled jobs, and `Pool.Audit` on the selected pools. Deployment must verify the actual endpoint permissions on each installed release. No privilege grants were performed during development.

The selector behavior was checked against public Proxmox sources on 2026-12-13: [VZDump selection logic](https://github.com/proxmox/pve-manager/blob/master/PVE/VZDump.pm), [backup API](https://github.com/proxmox/pve-manager/blob/master/PVE/API2/Backup.pm), [pool API](https://github.com/proxmox/pve-manager/blob/master/PVE/API2/Pool.pm), and [list parsing](https://github.com/proxmox/pve-common/blob/master/src/PVE/ParseUtils.pm). These upstream references inform the parser; they do not establish live compatibility with every earlier/later PVE 9 release. Unsupported responses remain explicit, and canary verification is required before deployment.

Tests use fictional identifiers and mocked APIs. They cover positive and absent pool evidence, node/type isolation, legacy NUL-separated lists, disabled jobs, 403/404/501 responses, malformed/future selectors, bounds, target dispatch, protected-guest rejection, sanitized errors and preflight fail-closed behavior.
