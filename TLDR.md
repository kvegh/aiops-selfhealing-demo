# AIOps quick overview

Source **2.21.0** targets the one-AAP demo design. Pair it with private AIOps
0.24.0, AutoDeploy Base 2.3.0, the TRA use case and the CCNG use case. See the
[README](README.md) for procedures, credentials and verification limits.

1. Deploy the use cases in this order: Base -> `tra` -> `command_center_ng`
   -> `aiops_selfhealing`.
2. **Deploy defined UseCases to AAP** with `aiops_selfhealing` applies
   `usecase-infra`, runs the target-local infrastructure job and then applies
   the application content.
3. Infrastructure runs directly on Base's AutoDeploy inventory. Base jobs
   create the saved RHEL guests and publish DNS. AIOps installs the vendor
   Zabbix appliance, the website and the Zabbix frontend.
4. **AIOps - Deploy TRA** runs the workflow **Deploy TRA** (`tra_flavour: aiops`), then
   **Deploy and publish Command Center NG**, then the selected Linux/Zabbix
   MCP jobs. Each MCP job registers its server for Claude and Codex.
5. Website recovery uses fixed EDA remediation. Agent-down diagnosis gives
   Claude the alarm only, with AAP-only remediation.

Saved MAC/IP/hostname values remain fixed; one AAP hosts AIOps at a time.
Local source checks passed; no live deployment of 2.18.0 is verified.
