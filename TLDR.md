# AIOps quick overview

Source **2.12.0** targets the one-AAP demo design. Pair it with private AIOps
0.20.0 and current AutoDeploy Base. See the [README](README.md) for
procedures, credentials and verification limits.

1. **Deploy defined UseCases to AAP** with `aiops_selfhealing` applies
   `usecase-infra`, runs the target-local infrastructure job and then applies
   the application content.
2. Infrastructure runs directly on Base's AutoDeploy inventory. Base jobs
   create the saved RHEL guests (not TRA) and publish DNS. AIOps installs the
   vendor Zabbix appliance, the website and the Zabbix frontend.
3. **AIOps - Deploy TRA** provisions only TRA, prepares its AAP certificate
   and address and the pinned shared Setup tasks, and lets Base publish the
   CCNG frontend.
4. **AIOps - Deploy Claude and MCP**, the selected Linux/Zabbix MCP jobs and
   CCNG follow in order.
5. Website recovery uses fixed EDA remediation. Agent-down diagnosis gives
   Claude the alarm only, with AAP-only remediation.

Saved MAC/IP/hostname values remain fixed; one AAP hosts AIOps at a time.
Local source checks passed; no live deployment of 2.12.0 is verified.
