# VirtualCaffeineIO ProxmoxMCP-Plus

This is a review-stage fork based on upstream v0.7.8. Production deployment is separate.

- Never use computer control, browser automation, mouse interaction or desktop screenshots to compensate for a missing MCP capability.
- Never access configured protected management guests administratively through MCP, guest execution, SSH, nested containers or another proxy. The production source/config is protected; only an operator supplies reviewed deployment overlays.
- Prefer typed native Proxmox API tools, then dedicated restricted host helpers with fixed argv and JSON output. Keep general host shell disabled; reject command injection, path traversal and arbitrary executable/argument forwarding.
- All targets are explicit. A guest/volume ID is scoped to target and node; identical IDs on different standalone hosts must not be conflated.
- Preserve existing credentials, TLS verification, target SSH settings, host-side wrappers, audit logs and mandatory VM/LXC deletion approval. Never copy production config, bearer/API/approval tokens, private keys or job databases into Git.
- Unknown permissions, filtered inventories, unsupported endpoints, ZFS allocation semantics, shared backends, clones or holds must remain unknown. Never present an orphan candidate as safe to delete.
- No deletion, host restart, migration, rollback or live deployment during patch assessment unless separately authorized for that exact operation and all required gates pass.
- Keep earlier PVE 9 and later PVE 9 compatible through capability probes and conservative optional-field parsing. Tests must cover 403, unsupported endpoints, filtered data and uncertain task submission.
- Approval requests are not approvals. Only an independently authenticated human operator may approve. Grants bind target/node/type/ID, principal, config/evidence digest, exact volume identities, force/purge, expiry and single use. Agents cannot expose an approve tool to themselves.
- For destructive retries, reconcile observed state/UPID first. Never blindly repeat a delete/restore/resize after timeout.

Run the focused VCIO tests and relevant upstream policy/dispatch tests before producing a review patch. Document exactly which components are connected to MCP and which remain design or standalone prototypes.
