# AIOps self-healing demo

Zabbix detects a problem, Event-Driven Ansible (EDA) reacts, AAP fixes it:

- **Big Bad Button website** (`redhat.vXY.<zone>`): someone in the audience
  presses the button, the page content disappears (real 404). Zabbix raises
  "Demo website content unavailable", a fixed EDA rule runs *AIOps - Restore
  Website Content* and, after the recovery, *AIOps - Arm Demo Button*. No AI.
- **testserver1 agent down**: Zabbix raises "Zabbix agent is not available",
  EDA runs *AIOps - Run Claude analyse and fix*. Claude Code gets only the
  alarm (host, trigger, event) in its prompt, investigates through three MCP
  servers (Zabbix read-only, linux-mcp read-only, AAP) and fixes the root
  cause by launching an existing AAP job template it picks itself (no hint,
  no allow-list). The session is watched live in Command Center NG (CCNG)
  at `ccng-aiops.vXY.<zone>`.

The TRA (the demo VM with Claude Code, Codex and CCNG) comes from the TRA use
case; the CCNG use case installs and publishes CCNG. AIOps adds only its MCP
servers, guardrails and permission profile (see [Deployment order](#deployment-order)).

Quick overview: [TLDR.md](TLDR.md). Decisions and their reasons:
[design_decisions_history.md](design_decisions_history.md). Open work:
[TODO.md](TODO.md). Earlier source review:
[docs/review-evidence-2026-12-17.md](docs/review-evidence-2026-12-17.md)
(incomplete; not a formal review report).

## Current state — 2.23.0

Source **2.23.0** pairs with private AIOps **0.26.0**, AutoDeploy code
**2.13.0** (private CaC 1.79.0), the TRA use case `ai-dev-environment`
**0.3.0** (workflow Deploy TRA) and CCNG **2.5.1** with private CCNG CaC **0.12.0**.

- **No guest firewall (2.23.0, user decision 2026-12-23):** *AIOps - Deploy
  Zabbix Agent* no longer opens 10050/tcp in firewalld; AutoDeploy's
  "Configure RHEL OS" (2.13.0) stops and disables firewalld on testserver1
  and the TRA. Appliance deployment stops and disables the appliance's
  iptables service. The hypervisor firewall protects the internal network.
  `redhat.rhel_system_roles` is no longer a requirement (unused).

- **Logins (2.19.0, user decisions 2026-12-22):** `redhat.vXY` has no Basic
  auth. `zabbix.vXY` keeps Basic auth with the AIOps login file. On
  `ccng-aiops.vXY`, AutoDeploy owns the hypervisor login (copied in by the
  CCNG publication); AIOps owns two extra users (private CaC), which the
  last play of *AIOps - Deploy TRA* adds. See
  [Frontend authentication updates](#frontend-authentication-updates).

- **Infrastructure job renamed (2.22.0, user decision 2026-12-23):** the
  job is **Deploy aiops_selfhealing Infrastructure** (was **Deploy External
  Prerequirements: aiops_selfhealing**). Deploying the use case creates it
  but no longer launches it; launch it yourself. Delete the old job on
  existing AAPs by hand.

- **Functional test covers Claude (2.21.0, user decision 2026-12-23):**
  *AIOps - Functional Test* also stops Zabbix agent 2 on testserver1 and
  requires the EDA-launched Claude repair. See [Functional test](#functional-test).
- **TRA workflow (2.20.0, user decision 2026-12-23):** **Deploy TRA** is now
  a TRA workflow (VM, then Claude and Codex setup in parallel).
  *AIOps - Deploy TRA* launches it with `workflow_launch`, reports the
  workflow job ID and waits for `successful` with `job_wait`
  (`job_type: workflow_jobs`). The rest of the chain is unchanged.
- **Modular TRA (2.18.0, user decisions 2026-12-22):** *AIOps - Deploy TRA*
  now launches **Deploy TRA** (`tra_flavour: aiops`, TRA use case), then
  **Deploy and publish Command Center NG** (`tra_vm_name: tra-aiops-vXY`,
  CCNG use case), then *AIOps - Configure Linux MCP* and *AIOps - Configure
  Zabbix MCP*. Each MCP job registers its server for Claude and Codex. AIOps
  no longer provisions the TRA, installs Claude or the AAP MCP server, downloads
  Setup code or publishes the CCNG frontend. The agent account is `ccng`; its
  Vertex AI settings come from the Base credential **AutoDeploy - Claude Vertex
  AI** through the TRA use case. *AIOps - Deploy Claude and MCP* and the
  credential *AIOps Claude Vertex AI* are removed. Not yet deployed or tested live.

- **Live status (2026-12-21 22:23 CET):** not yet deployed successfully through **Deploy
  defined UseCases to AAP**. On aap27-v56 the rerun (2.14.3) created testserver1 and
  the Zabbix appliance and completed appliance guest setup. It then stopped at
  **Publish DNS A record** for the `redhat.<zone>` alias: the legacy A record at that
  name still existed (it is gone; the alias is live on v56, checked 2026-12-22
  19:36 CET). The AAP content
  stage has not run. Next steps: private repository README, "Live state and next steps".
- **MCP servers at user level (2.17.0):** every CCNG agent on the TRA sees
  `aap-mcp`, `linux-mcp` and `zabbix`, in any folder.
- **Zabbix mirror (2.16.0):** *AIOps - Deploy Zabbix Agent* downloads the key, the
  repository package and the packages from `zabbix_repo_base` (default the
  Aliyun Zabbix mirror), because repo.zabbix.com stalls in the TLS handshake
  from the demo network. Packages stay verified against the pinned key.
- **CCNG sessions see the MCP servers (2.15.0):** the deployment links `.mcp.json`
  and `CLAUDE.md` into the CCNG session start folder `projects/`.
- **Slow Zabbix repository (2.14.4):** *AIOps - Deploy Zabbix Agent* downloads
  the Zabbix signing key and repository package with `get_url` (60 s timeout,
  3 retries). repo.zabbix.com needed 15–30 s for the TLS handshake on
  2026-12-22; the fixed 10 s fetch of `rpm_key`/`dnf` failed.
- **Define new VM form (2.14.0–2.14.2):** the expected guest record includes
  Base's `fqdn` (`<name>.<internal domain>`). AIOps sends `define_vm_memory_gib` (saved
  MiB divided by 1024, as text) and the exact range line `aiops - <start>-<end>` read from
  the Base form. This matches the Base form change of 2026-12-20; the first live
  deployment (Job 124 on v49 → Job 11 on v53) failed on the old inputs.
- **Stable website alias:** `redhat.<zone>` is a CNAME to the website of the
  AAP deployed last (`redhat.vXY.<zone>`). The website DNS launch passes
  `dns_alias_name` from the private `aiops_infra_website.alias`; Base moves an
  existing alias to this deployment. The website vhost and its certificate
  (same certificate name, expanded) cover the alias. The previously deployed
  website keeps only its versioned name. Retirement leaves the CNAME in place
  (it then points at a removed name); the next deployment moves it.

- The infrastructure entry `playbooks/aap-infra.yml` runs directly as the
  target-local job **Deploy aiops_selfhealing Infrastructure** on Base's **AutoDeploy** inventory. The old
  wrapper (`deploy-infrastructure.yml`, nested `ansible-playbook`, CMDB lookup)
  and the receipt/lifecycle reversal code are removed (user decision
  2026-12-21; use-case removal is not a current goal).
- DNS records use the Base publish job. The website and the Zabbix appliance
  frontend stay in AIOps (see [Infrastructure](#infrastructure)).
- Every job playbook uses the `autodeploy_no_log` switch (default `false`).
  Set it to `true` before production and rotate credentials used while it was off.

**Verified (2.18.0):** local unit tests on ansible-core 2.14 with a local
import shim (see [Tests](#tests)). **Not verified:** the core 2.20 test run,
any live deployment of 2.18.0 (TRA and CCNG use cases on a live AAP),
browser sign-in and formal acceptance.

## Deploy with AutoDeploy

Prerequisites:

- The target AAP has current AutoDeploy Base and is registered in the
  AutoDeploy inventory (`aap_vms`, with `vm_hypervisor`).
- The AutoDeploy CMDB catalog (`usecase_catalog` in `cmdb_state.yml` of the
  private AutoDeploy repository) has the key `aiops_selfhealing`
  (repository `kvegh/aiops-selfhealing-demo-secrets`, project label
  `aiops_selfhealing`, its GitHub read token variable), and **Update
  Deployable AAP UseCase Catalog** has run on the AAP.
- The TRA and CCNG use cases are deployed on the same AAP first (see
  [Deployment order](#deployment-order)).
- The owner hypervisor has the AutoDeploy web edge (nginx, certbot with an
  existing account, challenge webroot) on ports 80/443.

Steps:

1. Run **Deploy defined UseCases to AAP** with `aiops_selfhealing` and the
   target AAP. It applies `usecase-infra/` and `aap-content/` and creates
   **Deploy aiops_selfhealing Infrastructure**. It launches no job.
2. Launch **Deploy aiops_selfhealing Infrastructure** on that AAP (survey
   default: the target's `vXY`) and wait for success.
3. Run **AIOps - Deploy and test** on that AAP: project/inventory sync,
   agent, website, Zabbix, *AIOps - Deploy TRA* (TRA, CCNG, MCP jobs) and
   the functional test.

After a content rerun that recreates the Event Stream (new URL), run
*AIOps - Configure Zabbix* again.

### Deployment order

There is no dependency mechanism between use cases (user decision
2026-12-22). Deploy them to the AAP in this order with **Deploy defined
UseCases to AAP**:

1. Base (AutoDeploy): VM, DNS and proxy jobs, the Codex login pool and
   **AutoDeploy - Claude Vertex AI**.
2. `tra`: workflow **Deploy TRA**, jobs **Deploy TRA VM**, **Setup Claude
   agent**, **Setup Codex agent**, **Retire TRA**.
3. `command_center_ng`: **Deploy Command Center NG** and **Deploy and
   publish Command Center NG**.
4. `aiops_selfhealing` (this use case).

### Removal

- TRA and its CCNG frontend: **Retire TRA** of the TRA use case with
  `tra_flavour: aiops` (retires the proxy, the DNS name and the VM).
- Other AIOps VMs: Base **Shutdown VMs** / **Retire VMs**.
- Upgrade from 2.17.x: the CaC deployer does not delete objects that left
  the CaC. Delete *AIOps - Deploy Claude and MCP*, the credential *AIOps
  Claude Vertex AI* and its credential type on an AAP that has them. The old
  `aiops` account, its files and the old `ccng-aiops` proxy on an existing
  TRA are not migrated; deploy a new TRA instead.

## Infrastructure

`aap-infra.yml` is the job **Deploy aiops_selfhealing Infrastructure**
(private `usecase-infra/`). Inventory **AutoDeploy**;
credentials **AutoDeploy - CaC repository**, the CaC Vault (vault ID `cac`),
**AutoDeploy - AAP API** and **AutoDeploy - Hypervisor SSH**. Fixed extra
variables: `cac_repository`, `cac_repository_ref`, `aiops_cac_repository`,
`aiops_cac_repository_ref`, `usecase_target_aap`; survey: `deployment_version`
(must match the AAP name; the deployer sets it as the default).

The first play takes the owner hypervisor from the AAP record
(`vm_hypervisor`) and the shared network, DNS and account values from that
hypervisor in the inventory. It downloads only what the inventory cannot
supply: `credentials/all_creds.yml` of the AutoDeploy repository (encrypted
shared values) and the AIOps private settings. The job container is
temporary, so the downloaded files end with the job.

| Tag path | Started by | Work |
|---|---|---|
| all | Deploy defined UseCases to AAP | Base jobs for the saved RHEL guests; Zabbix appliance; Base DNS for the website and Zabbix names; website edge, certificates and Zabbix vhost; Basic-auth file; check 200/401 |
| `aiops_frontend_auth` | manual launch | Basic-auth file only |

Other tag selections, a limit or skip tags are refused.

**Base publish jobs (B).** Base **Publish DNS A record** publishes the
website and Zabbix names. The CCNG use case publishes the CCNG frontend on
the TRA with its own Basic-auth file. Gaps that stay in AIOps code:

- **Zabbix frontend:** the vendor appliance is not a Base guest (Base proxy
  accepts only guests in the AutoDeploy inventory), so AIOps keeps its vhost
  (`templates/proxy-vhost.conf.j2`) and certificate.
- **Website:** Base has no static-website job; AIOps keeps its vhost,
  pages, panic endpoint and certificate (`tasks/website-edge.yml`).

The VMs keep their saved names, MACs and addresses (AIOps range .60–.69).
One AAP hosts AIOps at a time. Base **Shutdown VMs** / **Retire VMs** remove
the VMs. The SSH options for the hypervisor and guests still disable host-key
verification (existing gap).

## Architecture

```
            redhat.vXY  zabbix.vXY  ccng-aiops.vXY   (public DNS, Let's Encrypt,
                 |           |          |          nginx on the hypervisor;
                 |      Basic auth  Basic auth     zabbix/ccng behind Basic auth)
  hypervisor ----+-----------+----------+-------------------------------------
   nginx: website (static, /api/panic -> GitLab webhook of the fault JT)
   libvirt network "internal" (DHCP reservations, DNS <name>.<internal domain>)
     |-- zabbix       Zabbix 7.4 vendor appliance, configured by CaC
     |                (webhook media type -> AAP Event Stream, Basic auth)
     |-- demo VM      Claude Code, linux-mcp, Zabbix MCP, CCNG (+ Codex)
     |                (tra-aiops-vXY, logical application target tra)
     |-- testserver1  monitored RHEL VM (Zabbix agent 2)
     '-- AAP VM       Event Stream -> rulebook activation -> job templates
```

The TRA use case owns the agent account `ccng`, the Claude CLI and its
Vertex AI settings (`env`, `model` in the user settings), the Codex CLI
(`CODEX_HOME` is `ccng-wd/codex`), the AutoDeploy CA trust and the AAP MCP
server of the deploying AAP at Claude user level. AIOps expects that server
under the name in `claude_aap_mcp_server` (private inventory). Each AIOps MCP
job keeps the provider settings and writes only the AIOps permission profile:
`dontAsk`, the AAP MCP allow list, approved AIOps servers and the full deny
list (`Bash`, `Edit`, `Write`, `NotebookEdit`, `WebFetch`, `WebSearch`), because
headless runs never show the workspace trust dialog. The jobs also need Podman
and the user runtime (`loginctl` linger) that the TRA use case prepares.

CCNG and AIOps share one account and layout: `claude_workspace_root` is the
account's `ccng-wd`, `claude_config_dir` is `claude` beneath it. Both the MCP
handshake and EDA-launched Claude set `CLAUDE_CONFIG_DIR` to that path. CCNG
starts each agent in its own folder under `projects`, so each MCP job
registers its server also at Claude user level and in the Codex
`config.toml` (every agent of the account sees it), links `CLAUDE.md` into
`projects/` (Claude reads it from parent folders) and the workspace
`.gitignore` excludes `.mcp.json`.

Each MCP service is checked with `claude mcp get`; a nonzero exit or a missing
Connected status fails the job. The certified modules do not expose these
Claude interfaces.

Native commands used where no module fits: `certbot certonly --webroot` (the hypervisor's existing ACME
account; no terms are accepted), `nginx -t` before each reload.

Rulebook: [`extensions/eda/rulebooks/aiops.yml`](extensions/eda/rulebooks/aiops.yml).
Webhook script (the accepted 20-line exception to "no scripts"):
[`playbooks/files/zabbix-event-stream.js`](playbooks/files/zabbix-event-stream.js);
Zabbix's shipped EDA media type sends no credentials, so it cannot post to an
authenticated Event Stream.

## Playbooks

| Playbook | Job template / runner | Purpose |
|---|---|---|
| `aap-infra.yml` | Deploy aiops_selfhealing Infrastructure | Infrastructure (see [Infrastructure](#infrastructure)) |
| `deploy-zabbix-appliance.yml` | imported by `aap-infra.yml` | Vendor appliance VM, shared account/key/sudo, root-password rotation, frontend wait |
| `deploy-tra.yml` | AIOps - Deploy TRA | Deploy TRA (workflow), Deploy and publish Command Center NG, then the selected MCP jobs, in order |
| `zabbix-config.yml` | AIOps - Configure Zabbix | Zabbix CaC: Admin password, host group, hosts, website check, webhook, action, read-only MCP user |
| `zabbix-agent.yml` | AIOps - Deploy Zabbix Agent | Agent 2 on testserver1; also the repair Claude finds |
| `demo_website.yml` | AIOps - Enable / Disable Demo Website | Button page or placeholder, button webhook target, arming |
| `inject_website_fault.yml` | AIOps - Simulate Website Outage | Button target: disarm, move the content aside |
| `restore_website_content.yml` | AIOps - Restore Website Content | EDA remediation (no AI) |
| `arm_demo_button.yml` | AIOps - Arm Demo Button | EDA action on the recovery: fresh nonce |
| `claude-mcp.yml` | AIOps - Configure Linux MCP / Configure Zabbix MCP | Guardrails, permission profile and one MCP server per job, for Claude and Codex |
| `claude-analyse-fix.yml` | AIOps - Run Claude analyse and fix | EDA-launched Claude run, report, AAP jobs, Zabbix recovery |
| `functional-test.yml` | AIOps - Functional Test | Website and Claude scenarios end to end |

Collections: [`collections/requirements.yml`](collections/requirements.yml)
(certified first, community where no certified module exists; resolved
through the target AAP's hub). containers.podman comes from Galaxy.

## Deploy only the TRA

Run **AIOps - Deploy TRA** on the configured AAP. It checks that the saved
TRA name `tra-aiops-vXY` matches the target AAP and the Gateway, then runs:

1. **Deploy TRA** (TRA use case workflow) with `tra_flavour: aiops`: VM, OS,
   Codex login, then the Claude and Codex agents in parallel.
2. **Deploy and publish Command Center NG** (CCNG use case) with
   `tra_vm_name: tra-aiops-vXY`: CCNG, its Basic-auth file (AutoDeploy
   hypervisor login), DNS name and proxy.
3. **AIOps - Configure Linux MCP** (`tra_linux_mcp`) and **AIOps - Configure
   Zabbix MCP** (`tra_zabbix_mcp`) in sequence when their booleans are true.
4. On the hypervisor: adds the AIOps users from the credential **AIOps TRA
   extra logins** to `/etc/nginx/tra-aiops-vXY.htpasswd` (one line per user,
   other lines stay). Without a value it skips with a visible message.

Each child ID and template name is reported (for Deploy TRA the workflow
job ID). A child failure stops the
sequence; nothing is retried automatically, and a wait timeout does not cancel
the external job.

## Frontend authentication updates

Launch **Deploy aiops_selfhealing Infrastructure** with job tag `aiops_frontend_auth` and the matching
`deployment_version` to rewrite only the shared Basic-auth file of the Zabbix
frontend. nginx reads it per request; no reload is needed.

Login ownership: the website `redhat.vXY` has no Basic auth. For
`ccng-aiops.vXY`, AutoDeploy owns the hypervisor login and the CCNG
publication copies it into the TRA login file; AIOps owns only its extra users
(private `vaulted_aiops_ccng_extra_htpasswd`). To change them, update that
value, apply the AIOps CaC and rerun *AIOps - Deploy TRA*. Removal: **Retire
TRA** removes the TRA login file with the proxy.

## Zabbix appliance administration

Appliance deployment configures the shared automation account, its public
keys and passwordless sudo (user approval 2026-12-09), using a separate SSH
alias so the Zabbix HTTP API host keeps its own connection. It tries the
shared key first, bootstraps through the vendor root login when needed and
applies the stable vaulted root-password hash, then stops and disables the
vendor iptables firewall (no guest firewall, user decision 2026-12-23). The
SSH key comes from the job's Machine credential. A fresh appliance answers HTTP before sshd, so the
job waits for the SSH banner before the first login (2.14.3).

The vendor appliance has Python 3.6.8; ansible-core 2.20 needs target Python
3.9+. Small `ansible.builtin.raw` tasks use the appliance's own account and
file tools; nothing is installed. See the
[core support matrix](https://docs.ansible.com/projects/ansible-core/2.20/reference_appendices/release_and_maintenance.html#ansible-core-support-matrix).
The domain list uses the installed `virsh` client (read-only).

Existing-appliance acceptance passed on 2026-12-11 (repeat without changes,
vaulted root password, shared-key sudo, guest shutdown/restore); details are
in the private companion. Lost-key recovery is out of scope: the vendor
bootstrap password no longer works after root rotation.

## Demo

- Website: *AIOps - Enable Demo Website* before the session, open
  `https://redhat.vXY.<zone>`, press the button; *Disable* afterwards.
- Agent down (manual, takes minutes and a model call): stop `zabbix-agent2`
  on testserver1, watch the session in CCNG (the job output names it); the
  job ends with Claude's report, the jobs it launched and the Zabbix
  recovery. Watch only; do not type into the EDA-run session.

## Website updates

Website playbooks and `web/*.j2` come from the same AAP project checkout.
Apply the matching private CaC, sync the code project, then run Enable.
Initial infrastructure and Enable/Disable share `playbooks/tasks/website-edge.yml`,
so a website update changes only its own vhost and directories. Host inputs:
`website_hostname`, `website_root`, `https_port`, `website_panic_rate`,
`website_panic_burst`; optional `website_vhost_file` keeps an existing vhost
filename.

The fault/recovery commands use guarded atomic moves of owned content. Their
`curl --resolve` probes keep the public hostname/SNI and real certificate
validation while connecting to loopback; native `uri` has no such override.
`nginx -t` validates the complete configuration before each graceful reload,
including configuration written by an earlier failed run, so the reload runs on
every website run (not idempotent on purpose).

`.enabled` records that the presenter enabled the website; `.armed` is the
nonce of one audience round. Disable removes both and the button's webhook
include; nginx then rejects panic requests, so an in-flight recovery job cannot
reactivate a disabled endpoint.

## Functional test

*AIOps - Functional Test* runs two rounds through nginx (POST of the armed
nonce to `/api/panic`). Each round requires the 404, EDA restore (200), Zabbix
recovery with a newer change time, a fresh nonce and exactly one successful
*Simulate Website Outage*, *Restore Website Content* and *Arm Demo Button* job.
Between rounds it runs Disable followed by a delayed Arm job: content stays
healthy, `/armed` returns 404 and panic requests return 423. An `always` block
runs Enable to restore the start state. Run it only on an authorized demo
target with no audience round in progress. A failed check fails the AAP job;
the final PASS message appears only when all checks pass.

After the website rounds it tests the Claude scenario
(`playbooks/tasks/claude-test-round.yml`): the agent trigger on testserver1
must be OK first. The test stops `zabbix-agent2` on testserver1 (the same
fault a presenter makes) and then requires, within about 25 minutes:

- one *AIOps - Run Claude analyse and fix* job launched by EDA after the
  fault, ending `successful` (its own check includes the Zabbix recovery);
- `zabbix-agent2` active on testserver1;
- the Zabbix trigger "Zabbix agent is not available" OK again with a newer
  change time (the problem was raised and resolved).

An `always` block starts the agent again, so a failed Claude run leaves the
demo usable. The job output names the Claude job ID; watch its session in
CCNG. The scenario needs a deployed TRA and makes one model call. Prerequisite
credential: *AIOps Guest SSH* on the job template (private CaC 0.24.0). Job
template timeout: 2700 s. Browser first sign-in and CCNG session visibility
are separate acceptance checks.

The website workflow passed this deployed test on 2026-12-09 (source
`bdb52d0`); later releases have not been retested live.

## Claude process result check

The analysis job passes only with a successful CLI exit, a non-error JSON
result and verified Zabbix recovery
([Claude Code CLI](https://code.claude.com/docs/en/headless#basic-usage):
zero is success). The timeout wrapper also returns nonzero on timeout.

## Configuration as code

Only code and generic examples live here; all configuration is in the private
companion `aiops-selfhealing-demo-secrets`:

- `usecase-infra/`: Hub requirements, the public project and the prerequisite
  job (applied before infrastructure).
- `aap-infra/`: VMs (names, MACs, addresses, sizes), Zabbix appliance image,
  website and frontends; read by `aap-infra.yml`.
- `inventory/`: hosts and variables of the AAP inventory *AIOps Inventory*
  (Git source, update on launch). No Vault values there.
- `aap-content/`: AAP objects applied after infrastructure (credentials,
  inventories, job templates, workflow, EDA objects). The website job
  templates use the small inventory *AIOps Website* and start without a sync.
- `env_variables.yml`: inline Vault values (vault ID `cac`) with more than one
  reader.

Values several use cases share (SSH key, Git and Hub tokens, the target AAP
token) come from the AutoDeploy private repository, never copied.

## Tests

Run with the project's core 2.20 execution environment (Python, PyYAML,
Ansible core; no extra dependency). The Python tests run actual playbook tasks
through native Ansible with synthetic data; Controller lookups and job launches
are replaced by local substitutes. They contact no AAP or host.

```sh
python3 -m unittest discover -s tests -p 'test_*.py' -v
node tests/browser_polling.test.js
```

- `test_autodeploy_inventory.py`: owner and shared values from the AutoDeploy
  inventory; refusal of unknown owners, wrong versions and missing values.
- `test_shared_vm_jobs.py`: Base VM job forms, saved identities, reuse, drift
  and failure stops.
- `test_tra_deployment.py` (TRA control source tests): child order (Deploy TRA as a workflow) and
  inputs, waits, failure handling, MCP selections, no TRA preparation left in
  the infrastructure playbook.
- `test_claude_layout.py`, `test_zabbix_appliance_bootstrap.py`,
  `test_website_disable_cleanup.py`, `browser_polling.test.js`: Claude layout and
  result check, appliance bootstrap, Disable cleanup, website page script.

2.18.0 evidence (ansible-core 2.14.18 on the development host): with a local,
uncommitted shim (no `trust_as_template`, job IDs compared as text) 42 of 43
Python tests and the browser test pass. The failing case
(`test_zabbix_appliance_bootstrap`, `bootstrap=False`) fails the same way on
2.17.0 under core 2.14. The core 2.20 run is still required.

## Credentials

| Credential | Type | Used by |
|---|---|---|
| AIOps Hypervisor SSH | Machine (AutoDeploy key) | website |
| AIOps Guest SSH | Machine (same key) | agent, MCP jobs, Claude analyse, test (agent stop/start) |
| AIOps AAP API | Red Hat Ansible Automation Platform (deployer token) | Zabbix (Event Stream lookup), website (public name, webhook key), TRA control job (child launches), Claude analyse (job list), test |
| AIOps Zabbix API | custom: Admin + read-only MCP passwords | Zabbix, Zabbix MCP, test |
| AIOps Event Stream login | custom: Basic-auth login | Zabbix webhook |
| AIOps CaC GitHub | Source Control | project of the inventory source |
| EDA: Decision Environment Registry, Event Stream Authentication, Controller Access | native EDA types | activation |
| AutoDeploy - CaC repository / CaC Vault / AAP API / Hypervisor SSH (Base) | Base credentials | infrastructure prerequisite |

## Continue from the repositories

Start here, then read the [decisions](design_decisions_history.md),
[TODO.md](TODO.md) and the private companion's README and decision history.
The Git repositories and the established protected credentials are the
recovery baseline; Beads is only the live tracker.

**Related owners:** [AutoDeploy](https://github.com/kvegh/aap-autodeploy-configascode)
provides Base (VM jobs, publish jobs, use-case deployer, catalog);
[CCNG](https://github.com/kvegh/command-center-ng) installs on an existing
guest and publishes it (**Deploy and publish Command Center NG**); the TRA use
case [`ai-dev-environment`](https://github.com/kvegh/ai-dev-environment)
creates and prepares the TRA (**Deploy TRA**, **Retire TRA**).

Retire CloudCLI from AIOps only after a clean CCNG deployment on the new demo
VM and a successful AIOps demo test with it.

## Decisions (summary)

- Website scenario EDA-only; Claude only for the agent-down scenario, finds
  the fix itself; alarm context in the prompt, never the fix.
- Clean Zabbix 7.4 appliance configured with community.zabbix; custom
  webhook to the authenticated Event Stream.
- Claude watched with CCNG on the demo host.
- linux-mcp from Red Hat's image (pinned digest), Zabbix MCP from the pinned
  upstream source; no custom MCP code.
- Native credential types first; one vault (cac), inline values, secrets only
  in credentials.
- Infrastructure on Base's AutoDeploy inventory and Base jobs; AIOps keeps
  only what Base does not cover (2026-12-21).
- Content priority: certified/validated, then community, then raw API.
