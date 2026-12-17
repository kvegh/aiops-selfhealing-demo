# AIOps quick overview

Source **2.9.2** targets the existing one-AAP demo design. Pair current private
0.16.0 configuration with matching Base optional saved-MAC support. See the
[README](README.md) for credentials, procedures and verification limits.

1. The Base use-case deployer applies prerequisite CaC and starts the target-local
   infrastructure job before application content.
2. Infrastructure uses shared Base jobs for saved deployment RHEL guests and the
   existing vendor appliance/frontend installer. It excludes TRA initially.
3. AIOps - Deploy and test later creates/prepares only TRA through the narrow
   prerequisite path, then runs the existing Claude/MCP and CCNG jobs.
4. Website recovery uses fixed EDA remediation. Agent-down diagnosis gives Claude
   the alarm only, with existing diagnostic permissions and AAP-only remediation.

Saved MAC/IP/hostname values remain fixed. No second concurrent target or silent
key rotation is supported. Receipt-aware shared-job deployment is refused until
exact protected provenance is integrated. Preserve lifecycle and CloudCLI holds.

Focused source checks passed; this does not establish deployed functionality.
The [review evidence](docs/review-evidence-2026-12-17.md) lists missing tools,
security/runtime decisions and the proposed full AAP acceptance scope.
