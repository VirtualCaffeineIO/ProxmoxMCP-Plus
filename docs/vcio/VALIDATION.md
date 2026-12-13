# Candidate validation

- Full local suite: **1,610 passed, 39 skipped**. Skips include optional integration tests that require separate services or explicitly configured live environments.
- New inspection, approval and protection tests cover read-only behavior, malformed/unsupported responses, 403 errors, exact target dispatch, hidden dependencies, private runtime management-resource configuration, aliases, batches, persisted retries, expiry, changed plans and concurrent single consumption.
- Ruff passed for new implementation/tests and the test bootstrap. Mypy passed for the four new implementation modules with imported modules followed silently.
- Manifest/catalog registration and read-only annotation contracts pass. Existing command-policy tests pass; deletion token checks are unchanged.
- The staged candidate was checked for known credential strings, private-key markers, environment-specific identifiers and sensitive filenames. No findings were returned. This is a bounded review check, not a guarantee about unknown secrets or unrelated inherited upstream history.
- Public documentation and tool coverage are generic and derived from public upstream source. Private deployment assessments, live discovery/configuration and operational evidence remain outside the Git checkout. Commit identity uses the public account name and GitHub noreply address.
- Tests ran locally on Windows/Python3.15. No production deployment, live mutation, protected-management access or deletion occurred. Linux CI and earlier/later PVE9 canary verification remain required before deployment.
- Preflight remains fail-closed. The approval store is an isolated prototype, not a deployed human approval workflow. Review the staged implementation limits before merging or packaging a production release.
