# AIOps self-healing demo

Version **2.0.0** (lean rewrite in progress, WF4 review of 2026-12-03).

Zabbix detects a problem, Event-Driven Ansible (EDA) reacts:
- **Big Bad Button website** (`redhat.vXY.<zone>`): fixed EDA rule restores it (no AI).
- **testserver1**: EDA starts Claude, which investigates through MCP servers
  (Zabbix, linux-mcp, AAP) and fixes the problem through an AAP job template.
  The Claude session is watched with Command Center NG (`ccng.vXY.<zone>`).

Deployed by the AutoDeploy use case deployer: `aap-infra` (VMs and hypervisor
side), `aap-config`, `aap-content`. Configuration lives only in the private
companion repository `aiops-selfhealing-demo-secrets`.

The pre-rewrite code (1.8.1) is kept read-only in [`archive/`](archive/).
This README is completed with the rewrite.
