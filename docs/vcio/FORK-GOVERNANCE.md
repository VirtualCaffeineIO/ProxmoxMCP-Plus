# VirtualCaffeineIO fork

Repository: https://github.com/VirtualCaffeineIO/ProxmoxMCP-Plus

Upstream: https://github.com/im-xiangda-li/ProxmoxMCP-Plus

Base: v0.7.8 / 8653f529fccda3beb61a98a843282ca7c4300d56. Preserve the upstream MIT license and attribution. The repository lives under the VirtualCaffeineIO account; GitHub reports this owner as a User, not an Organization.

Use `vcio/main` as the fork's reviewed baseline. Keep upstream history/reference separately and integrate upstream updates through review branches. Never push directly to the upstream repository, force-rewrite fork main or publish deployment credentials. Proposed code goes to a draft PR. Do not merge, tag a production release or deploy as part of assessment.

The package version remains 0.7.8 in this review candidate for baseline compatibility, not as a claim that the fork patch is an upstream release. Assign a distinct fork build/release identifier and owner-specific container namespace before packaging any production image. Review inherited Actions/release/package workflows and permissions before enabling publication. No production secrets belong in GitHub Actions.

Keep live evidence/configuration outside this Git tree. Ignore live JSON config, environment files, private-key containers, credentials, logs and SQLite databases. Review staged diffs and scan for credential literals before every push. Documentation examples use placeholders and operation schemas, not real secrets.

The protected deployed source is not an agent deployment channel. An operator provides a sanitized source overlay and performs any approved rollout using the existing process. Discovery, verification and future administration should then occur through MCP. Desktop control, direct hypervisor shells and protected management guest bypasses are not fallbacks.

Development entry points: [assessment](ASSESSMENT.md), [tool catalog](TOOL-COVERAGE.md), [classified backlog](BACKLOG.md), [implementation plan](IMPLEMENTATION-PLAN.md).
