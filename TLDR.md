# AIOps quick overview

Source **2.11.1** targets the existing one-AAP demo design. Pair private AIOps
0.18.2 and Setup 0.9.1 with matching Base optional saved-MAC support. See the
[README](README.md) for credentials, procedures and verification limits.

1. Private CaC prepares the existing Hub pins in `usecase-infra` before the
   prerequisite project sync. The Base deployer then starts target-local
   infrastructure before application content.
2. Infrastructure uses shared Base jobs for saved deployment RHEL guests and the
   existing vendor appliance/frontend installer. It excludes TRA initially.
3. **AIOps - Deploy TRA** checks the inventory and CCNG installer account
   before provisioning. The private profile must specify the same account
   and home. The prerequisite prepares the local AAP certificate
   and address. It verifies the pinned
   shared Setup tasks by SHA-256 before use. Those tasks install Git, Podman
   and the pinned Claude binary. They prepare the account and enable lingering.
   Shared Setup reads the personal administrator and laptop key from private
   AutoDeploy access settings. The wheel rule allows passwordless sudo.
4. **AIOps - Deploy Claude and MCP** configures Vertex AI, the workspace,
   permissions and the deploying AAP connection. **AIOps - Configure Linux MCP**
   and **AIOps - Configure Zabbix MCP** run in sequence when selected.
   Private CaC enables both by default. Each job checks its own connection.
   The parent rechecks the saved CCNG account before it starts installation.
5. Website recovery uses fixed EDA remediation. Agent-down diagnosis gives Claude
   the alarm only, with existing diagnostic permissions and AAP-only remediation.

Saved MAC/IP/hostname values remain fixed. No second concurrent target or silent
key rotation is supported. Receipt-aware shared-job deployment is refused until
exact protected provenance is integrated. Preserve lifecycle and CloudCLI holds.

Focused source checks passed; this does not establish deployed functionality.
The [review evidence](docs/review-evidence-2026-12-17.md) lists missing tools,
security/runtime decisions and the proposed full AAP acceptance scope.
