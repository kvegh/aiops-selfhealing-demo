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

Quick overview: [TLDR.md](TLDR.md). Decisions and their reasons:
[design_decisions_history.md](design_decisions_history.md). Open work:
[TODO.md](TODO.md). Earlier source review:
[docs/review-evidence-2026-12-17.md](docs/review-evidence-2026-12-17.md)
(incomplete; not a formal review report).

## Current state — 2.17.0

Source **2.17.0** pairs with private AIOps **0.21.0**, private Setup **0.8.0**
and AutoDeploy code **1.48.0** with private CaC **1.47.0** (AutoDeploy
inventory, saved-MAC **Define new VM**, **Publish DNS A record** with its
stable alias, **Publish HTTPS reverse proxy**).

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
  target-local prerequisite job on Base's **AutoDeploy** inventory. The old
  wrapper (`deploy-infrastructure.yml`, nested `ansible-playbook`, CMDB lookup)
  and the receipt/lifecycle reversal code are removed (user decision
  2026-12-21; use-case removal is not a current goal).
- DNS records and the CCNG reverse proxy use the Base publish jobs. The
  website and the Zabbix appliance frontend stay in AIOps (see
  [Infrastructure](#infrastructure)).
- Every job playbook uses the `autodeploy_no_log` switch (default `false`).
  Set it to `true` before production and rotate credentials used while it was off.

**Verified:** syntax checks and local unit tests on ansible-core 2.14 (see
[Tests](#tests)). **Not verified:** the core 2.20 test run, any live
deployment of 2.12.0, the Base publish jobs on a live AAP, browser sign-in
and formal acceptance.

## Deploy with AutoDeploy

Prerequisites:

- The target AAP has current AutoDeploy Base and is registered in the
  AutoDeploy inventory (`aap_vms`, with `vm_hypervisor`).
- The AutoDeploy CMDB catalog (`usecase_catalog` in `cmdb_state.yml` of the
  private AutoDeploy repository) has the key `aiops_selfhealing`
  (repository `kvegh/aiops-selfhealing-demo-secrets`, project label
  `aiops_selfhealing`, its GitHub read token variable), and **Update
  Deployable AAP UseCase Catalog** has run on the AAP.
- The CCNG use case is deployed on the same AAP (it supplies **Deploy
  Command Center NG**).
- The owner hypervisor has the AutoDeploy web edge (nginx, certbot with an
  existing account, challenge webroot) on ports 80/443.

Steps:

1. Run **Deploy defined UseCases to AAP** with `aiops_selfhealing` and the
   target AAP. It applies `usecase-infra/`, starts **Deploy External
   Prerequirements: aiops_selfhealing** and waits, then applies `aap-content/`.
2. Run **AIOps - Deploy and test** on that AAP: project/inventory sync,
   agent, website, Zabbix, TRA (with the CCNG frontend), MCP jobs, CCNG and
   the functional test.

After a content rerun that recreates the Event Stream (new URL), run
*AIOps - Configure Zabbix* again.

Upgrade from releases before 2.12.0: the TRA path removes the CCNG vhost
that older AIOps releases wrote (only a file with the old AIOps header) and
hands the name to Base. Run **AIOps - Deploy TRA** once after the upgrade.

## Infrastructure

`aap-infra.yml` is the job **Deploy External Prerequirements:
aiops_selfhealing** (private `usecase-infra/`). Inventory **AutoDeploy**;
credentials **AutoDeploy - CaC repository**, the CaC Vault (vault ID `cac`),
**AutoDeploy - AAP API** and **AutoDeploy - Hypervisor SSH**. Fixed extra
variables: `cac_repository`, `cac_repository_ref`, `aiops_cac_repository`,
`aiops_cac_repository_ref`, `usecase_target_aap`; survey: `deployment_version`
(must match the AAP name).

The first play takes the owner hypervisor from the AAP record
(`vm_hypervisor`) and the shared network, DNS and account values from that
hypervisor in the inventory. It downloads only what the inventory cannot
supply: `credentials/all_creds.yml` of the AutoDeploy repository (encrypted
shared values) and the AIOps private settings. The job container is
temporary, so the downloaded files end with the job.

| Tag path | Started by | Work |
|---|---|---|
| all | Deploy defined UseCases to AAP | Base jobs for the saved RHEL guests except TRA; Zabbix appliance; Base DNS for the website and Zabbix names; website edge, certificates and Zabbix vhost; Basic-auth files; check 200/401 |
| `aiops_tra_prepare` | AIOps - Deploy TRA | Base jobs for TRA; CA trust and AAP name on TRA; shared Setup tasks; Basic-auth files; Base DNS and HTTPS proxy for the CCNG name; check 401 |
| `aiops_frontend_auth` | manual launch | Basic-auth files only |

Other tag selections, a limit or skip tags are refused.

**Base publish jobs (B).** Base **Publish DNS A record** publishes every
name. Base **Publish HTTPS reverse proxy** publishes the CCNG frontend on
TRA. It needs `/etc/nginx/<guest>.htpasswd` (root:nginx 0640); AIOps writes it
from `vaulted_aiops_frontend_htpasswd`. Gaps that stay in AIOps code:

- **Zabbix frontend:** the vendor appliance is not a Base guest (Base proxy
  accepts only guests in the AutoDeploy inventory), so AIOps keeps its vhost
  (`templates/proxy-vhost.conf.j2`) and certificate.
- **Website:** Base has no static-website job; AIOps keeps its vhost,
  pages, panic endpoint and certificate (`tasks/website-edge.yml`).
- **CCNG timing:** TRA is created only by the TRA path, so its proxy is
  published there, not in the full path.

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

The AAP MCP server listens on port 8448 of the AAP VM only (the hypervisor
publishes 443), with an AutoDeploy CA certificate for the AAP's public name.
The TRA path trusts the AutoDeploy CA and resolves the AAP's public name to
the AAP VM's internal address (`/etc/hosts`). Claude Code gets the CA
through `NODE_EXTRA_CA_CERTS`. Claude's permissions (dontAsk, MCP allow list,
deny list) are in the agent account's user settings, because headless runs
never show the workspace trust dialog.

CCNG and AIOps share one account and layout: `claude_workspace_root` is the
account's `ccng-wd`, `claude_config_dir` is `claude` beneath it. Both the MCP
handshake and EDA-launched Claude set `CLAUDE_CONFIG_DIR` to that path. CCNG
deployments use its `main` branch. CCNG starts each agent in its own folder
under `projects`, so the deployment registers the three MCP servers also at
Claude user level (every agent of the account sees them), links `CLAUDE.md`
into `projects/` (Claude reads it from parent folders) and the workspace
`.gitignore` excludes `.mcp.json`, which holds the AAP token.

Each MCP service is checked with `claude mcp get`; a nonzero exit or a missing
Connected status fails the job. The certified modules do not expose these
Claude interfaces.

Native commands used where no module fits: `update-ca-trust extract` (OS
trust store), `certbot certonly --webroot` (the hypervisor's existing ACME
account; no terms are accepted), `nginx -t` before each reload.

Rulebook: [`extensions/eda/rulebooks/aiops.yml`](extensions/eda/rulebooks/aiops.yml).
Webhook script (the accepted 20-line exception to "no scripts"):
[`playbooks/files/zabbix-event-stream.js`](playbooks/files/zabbix-event-stream.js);
Zabbix's shipped EDA media type sends no credentials, so it cannot post to an
authenticated Event Stream.

## Playbooks

| Playbook | Job template / runner | Purpose |
|---|---|---|
| `aap-infra.yml` | Deploy External Prerequirements: aiops_selfhealing | Infrastructure (see [Infrastructure](#infrastructure)) |
| `deploy-zabbix-appliance.yml` | imported by `aap-infra.yml` | Vendor appliance VM, shared account/key/sudo, root-password rotation, frontend wait |
| `deploy-tra.yml` | AIOps - Deploy TRA | TRA path of the prerequisite, mandatory AAP MCP, selected optional MCP jobs and CCNG, in order |
| `zabbix-config.yml` | AIOps - Configure Zabbix | Zabbix CaC: Admin password, host group, hosts, website check, webhook, action, read-only MCP user |
| `zabbix-agent.yml` | AIOps - Deploy Zabbix Agent | Agent 2 on testserver1; also the repair Claude finds |
| `demo_website.yml` | AIOps - Enable / Disable Demo Website | Button page or placeholder, button webhook target, arming |
| `inject_website_fault.yml` | AIOps - Simulate Website Outage | Button target: disarm, move the content aside |
| `restore_website_content.yml` | AIOps - Restore Website Content | EDA remediation (no AI) |
| `arm_demo_button.yml` | AIOps - Arm Demo Button | EDA action on the recovery: fresh nonce |
| `claude-mcp.yml` | AIOps - Deploy Claude and MCP / Configure Linux MCP / Configure Zabbix MCP | Provider, permissions and one MCP connection per job |
| `claude-analyse-fix.yml` | AIOps - Run Claude analyse and fix | EDA-launched Claude run, report, AAP jobs, Zabbix recovery |
| `functional-test.yml` | AIOps - Functional Test | Website scenario end to end |

Collections: [`collections/requirements.yml`](collections/requirements.yml)
(certified first, community where no certified module exists; resolved
through the target AAP's hub). containers.podman comes from Galaxy.

## Deploy only the TRA

Run **AIOps - Deploy TRA** on the configured AAP. It checks the prerequisite's
fixed target and launch form, then launches it with `tags: aiops_tra_prepare`
and the matching `deployment_version`:

1. Base jobs reconcile only the saved TRA. The job downloads
   `playbooks/tasks/tra-common.yml` from the pinned private Setup commit and
   checks its SHA-256. On the RHEL 9 guest it checks hostname and account,
   applies CA trust and the AAP name, then prepares Git, Podman, the user
   runtime and the pinned Claude CLI. Base publishes the CCNG name and proxy.
2. **AIOps - Deploy Claude and MCP** sets up the provider, permissions and the
   deploying AAP's MCP endpoint.
3. **AIOps - Configure Linux MCP** (`tra_linux_mcp`) and **AIOps - Configure
   Zabbix MCP** (`tra_zabbix_mcp`) run in sequence when their booleans are true.
4. **Deploy Command Center NG** runs once after all selected checks succeed.

Each child ID and template name is reported. A child failure stops the
sequence; nothing is retried automatically, and a wait timeout does not cancel
the external job.

## Frontend authentication updates

Launch the prerequisite with job tag `aiops_frontend_auth` and the matching
`deployment_version` to rewrite only the Basic-auth files (Zabbix file and
per-guest Base files). nginx reads them per request; no reload is needed.

## Zabbix appliance administration

Appliance deployment configures the shared automation account, its public
keys and passwordless sudo (user approval 2026-12-09), using a separate SSH
alias so the Zabbix HTTP API host keeps its own connection. It tries the
shared key first, bootstraps through the vendor root login when needed and
applies the stable vaulted root-password hash last. The SSH key comes from the
job's Machine credential. A fresh appliance answers HTTP before sshd, so the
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

The agent-down scenario is a manual test. Browser first sign-in and CCNG
session visibility are separate acceptance checks.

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
- `test_tra_deployment.py` (TRA control source tests): child order, waits,
  failure handling, MCP selections, single CCNG run, pinned Setup download.
- `test_claude_layout.py`, `test_zabbix_appliance_bootstrap.py`,
  `test_website_disable_cleanup.py`, `browser_polling.test.js`: Claude layout and
  result check, appliance bootstrap, Disable cleanup, website page script.

2.12.0 evidence (ansible-core 2.14.18 on the development host, collections
replaced by stubs for syntax checks): all playbooks pass `--syntax-check`;
`test_autodeploy_inventory`, `test_shared_vm_jobs`, `test_website_disable_cleanup`
and the browser test pass. Three modules need core 2.20 (`trust_as_template`);
with a local import shim their results are unchanged from 2.11.0. The core 2.20
run is still required.

## Credentials

| Credential | Type | Used by |
|---|---|---|
| AIOps Hypervisor SSH | Machine (AutoDeploy key) | website |
| AIOps Guest SSH | Machine (same key) | agent, Claude, CCNG node |
| AIOps AAP API | Red Hat Ansible Automation Platform (deployer token) | Zabbix (Event Stream lookup), website (public name, webhook key), Claude (job list, AAP MCP), test |
| AIOps Zabbix API | custom: Admin + read-only MCP passwords | Zabbix, Zabbix MCP, test |
| AIOps Event Stream login | custom: Basic-auth login | Zabbix webhook |
| AIOps Claude Vertex AI | custom: project, region, ADC JSON | Claude |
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
guest; the private `Setup-Agentic-Dev-Environment` supplies
`playbooks/tasks/tra-common.yml`.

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
