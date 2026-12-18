# AIOps self-healing demo

Source **2.11.1** pairs with private AIOps **0.18.2**, private Setup **0.9.1**
and Base **1.14.0** or later with saved-MAC support. The [TRA deployment](#deploy-only-the-tra)
shares account and Claude installation with TRA-dev. AIOps requires a connection
to the deploying AAP and selects both optional Linux and Zabbix integrations.
AutoDeploy's **Deploy TRA-dev VM** selects neither optional integration.

The TRA, Claude and Command Center NG (CCNG) must use the same service
account and home. Apply the matching private configuration and
synchronize the AIOps inventory before deployment. An older installation
under a different account needs separate migration. No account is renamed.

The personal SSH administrator is separate from the service and automation
accounts. Use the [AutoDeploy access settings](#tra-administrator-access)
before running the TRA job. Apply matching AutoDeploy and CCNG settings
and synchronize the AIOps inventory. Live alignment remains unverified.

All 12 TRA control cases, 10 Claude layout and result cases and four inventory
reader cases passed with synthetic inputs. Strict offline production lint
reported no rule findings in 15 files for the infrastructure and control jobs.
Full MCP lint still needs `community.zabbix`. The local Controller collection
was 4.8.8. Verify the declared 4.8.11 on the target. Live deployment, repeat
execution, recovery, browser sign-in and formal acceptance remain open.

Hub staging reference patch `b2e47c94848e19f13df9a0b94a8bee09175a979a` is published on owning
`main`, verified by fresh SSH remote readback. All fourteen collection pins
remain unchanged; this documentation correction is not formal acceptance.

The process-result correction is implementation
`ebc18e7b86ba66ae0e46a42ba810fcac9eaf86ac`; fresh SSH readback verified its
publication on owning `main`. It has local boundary-test evidence only.

Base integration implementation `49109f827562f391524bcda6f26a4a578800332a` is published on
owning `main`; fresh SSH remote readback verified its containment through
`3bcf4ad647ab23f45a59166dc17e13bad92d2ca6`. This is source delivery only.

Removal treats a VM created by Deploy UseCase as one complete unit, including
later workload data and its snapshots; the user confirmed that data is volatile.
Pre-existing/reused VMs and separate runtime-created resources remain preserved.
Exact creation identity and bounded artifact checks still apply.

The user approved a cross-AAP shared-VM registry addition on 2026-12-13.
Receipt producers identify the actual libvirt provider through its host
UUID and list every selected deployment infrastructure VM reference, including
reused guests. Registry identity is provider UUID plus domain UUID; aliases and
IP addresses do not establish it. References grant no deletion provenance, and
the runtime-created TRA remains excluded. The owning source now emits top-level
`provider_uuid`, full `referenced_vms` for selected created/reused guests and the
same provider identity on every `created_vms` proof. A prior creation proof
without the actual provider identity must be reconciled; it is not silently
upgraded from today's alias or address. Partial references stay in incomplete
receipts, and completion requires matching references for all creation proofs.
Use matching AutoDeploy source with its global encrypted VM consumer registry
and exact last-consumer retirement; this repository's receipt alone cannot
establish exclusive use. Combined deployed acceptance remains unverified.

A reference's creation flag represents exact retained creation provenance,
including an owned rerun. It is true only for this run's proven creation or a
prior creation proof matching provider UUID, domain UUID and name. Genuinely
unowned reuse remains false; matching a name alone never upgrades ownership.
Missing indicators default to false; only successful actual creation branches
pass true. Nil or malformed domain/provider identities stop before a usable
receipt is published.

The existing virt modules do not return the host UUID, so a read-only
`virsh --connect qemu:///system capabilities` uses their existing provider URI
and client dependency; native XML tasks parse its `/capabilities/host/uuid`.
No connection alias, credential value or source-route argument enters VM
registry identity. Earlier references are retained across repeated/tagged runs.


Quick overview: [TLDR.md](TLDR.md). Current [source review evidence](docs/review-evidence-2026-12-17.md)
is incomplete and includes the proposed acceptance scope; it is not a successful
formal review report.

## Claude process result check

Version 2.9.1 requires a successful CLI exit, a non-error JSON result and verified
Zabbix recovery before the analysis job can pass. Reporting and recovery context
still appear before the final guard. The official
[Claude Code CLI procedure](https://code.claude.com/docs/en/headless#basic-usage)
defines zero as success and nonzero as failure. The private source declares
Claude Code 2.1.331; the installed target binary remains unverified here.
The existing timeout wrapper also returns nonzero on timeout.

Run `python3 -m unittest discover -s tests -p test_claude_layout.py -v` in the
existing core 2.20 environment. One native boundary regression checks five
combinations of process exit, JSON error and monitoring recovery. It executes
a harmless local process in place of Claude and uses the actual result parser
and final assertion. It calls no model, MCP server or AAP API. The regression
first reproduced the old false success for exit 1 and 124 with otherwise
successful fields. Live agent recovery remains a separate acceptance check.

## Current Base integration

The use-case deployer applies AIOps `usecase-infra` CaC, then starts and waits for
**Deploy External Prerequirements: aiops_selfhealing** on the selected AAP. That
job runs `playbooks/deploy-infrastructure.yml`. Only after infrastructure succeeds
does the deployer continue with AAP configuration and application content.

Private 0.17.0 places the fourteen existing Hub requirements and their remote/
repository synchronization definitions in `usecase-infra`, before the first
prerequisite project sync. Versions and providers are unchanged. This corrects
source dependency ordering; actual target Hub availability and synchronization
remain unverified until the authorized deployment is tested.

Website recovery, EDA, alarm-only Claude diagnosis, model/login settings,
CCNG's owning installer and vendor appliance delivery retain their existing code.

The prerequisite uses the existing Base repository, Vault and API credentials.
Its fixed inputs are `cac_repository`, `cac_repository_ref`,
`aiops_cac_repository`, `aiops_cac_repository_ref` and `usecase_target_aap`.
The survey accepts `deployment_version`, which must match the full AAP name.
There is no new credential source. The job downloads one owner checkout and one
AIOps checkout. Shared Vault values load before dependent references. The exact
CMDB owner and the actual owner inventory must agree on the target AAP.
Native inventory resolution retains per-host settings and lazy shared values.

A small native `ansible-playbook` argv call runs the existing complete
infrastructure playbook. A static `import_playbook` parses before these private
checkouts exist and cannot run inside a cleanup block. The owning wrapper uses
`block/always`; its private checkout directories contain the Vault input,
routing context and temporary SSH key, and are removed after success or task
failure. Protected files use mode 0600. Nested output is not printed, and no
secret or private configuration is returned as a workflow artifact. A forced
process termination can prevent Ansible cleanup; no hard-kill guarantee is made.

The full path provisions only deployment RHEL guests. It excludes TRA, which
remains a later runtime action. The existing **AIOps - Deploy TRA** job requests
only `aiops_tra_prepare` on the same prerequisite. That path provisions the saved
TRA, sets up trust and name resolution, and runs shared Setup tasks. The parent
then starts the selected MCP jobs and CCNG. `aiops_frontend_auth` never provisions guests.
Unknown, combined or skipped tag selections are refused by the owning entry.

Both VM paths call **Define new VM**, **Deploy defined VMs** and
**Configure RHEL OS** with one exact saved guest. They retain its MAC, address,
name and resources. A matching existing Git definition is reused; a mismatch
stops. The actual shared inventory is refreshed and its imported guest checked
before creation. Unsupported forms, absent MAC admission or a different owner
source stop before VM registration. Each child must succeed before the next.
Shared RHEL setup reconciles the selected existing guest on a repeat.

The user confirmed one AAP per use case for now. Saved fixed identities stay in
place. Future central identity management is deferred; no central allocation
system is introduced here. Existing retirement, CloudCLI and provenance holds
remain. Receipt mode is opt-in in the earlier infrastructure source and absent
from current private declarations. The current owning entry refuses receipt-aware
deployment before mutation because shared-job creation does not yet provide the
required exact protected provenance. It does not fabricate a receipt.

The source assessment is commit `61c2647`. The integration tests below cover
source behavior; formal full CoP/APME and authorized deployed functional checks
remain unperformed for this adaptation.

## Deployment-only infrastructure reversal

The user approved explicit owning reversal playbooks and one protected lifecycle
record per AAP instance on 2026-12-13. AutoDeploy remains the combined removal
owner; AIOps supplies an actual deployment receipt and its reversal/verification
hooks. The source work does not authorize or perform live removal. Shared-object
versioning and EE-version consumer mappings remain deferred.

The receipt covers only effects of `Deploy UseCase` infrastructure jobs. It must
distinguish newly created guests from preexisting guests, preserve earlier
baselines on repeat, and exclude the runtime-created TRA. Reversal must preserve
shared ACME/base resources, runtime-created data and later configuration edits.
Missing provenance or unavailable prior protected values blocks the dependent
change; an incomplete receipt never claims complete cleanup coverage.

The caller supplies owner-private `usecase_infra_receipt_file` and
`usecase_infra_previous_receipt_file` paths. The outer AutoDeploy lifecycle
encrypts persisted receipt data with the established Vault input; receipt output
and temporary protected data must never be published unencrypted. Implementation,
source fixtures and live acceptance are separate outcomes and are recorded below
when verified. The implementation commit is recorded in the decision history after publication.

Receipt-aware deployment preserves shared appliance downloads/base images as
`retained_shared` entries with the logical `base` consumer. It refuses an
unknown preexisting Zabbix appliance before mutation: the normal bootstrap
converges account, keys, sudo and root credentials, whose earlier state cannot
be inferred. Fresh appliances and repeats with protected creation provenance
are the supported route; ordinary untracked deployment remains unchanged.

The source now emits a protected receipt containing the earliest before state,
actual latest applied fields, exact newly created VM identities and four owning
hooks: `playbooks/lifecycle-preflight.yml`, `lifecycle-before-retire.yml`,
`lifecycle-after-retire.yml` and `lifecycle-verify.yml`. Their SHA256 values are
computed from the actual checked-out files; AutoDeploy pins the whole source
commit independently. The earlier receipt-aware catalog used `infra_repository`, `infra_ref` and
`infra_playbook`. These are historical lifecycle bindings, not the current
prerequisite entry. The current shared-job path refuses receipt mode until
its protected creation evidence is integrated; owning reversal hooks remain
available for their existing supported receipts.

This first draft holds combined removal before quiesce when any referenced VM
is retained and the receipt has external effects/hooks. The owning reversals do
not yet prove sharing-aware cleanup of those external resources. Referenced VMs
stay protected and the operation needs explicit reconciliation; no automatic
bypass or additional external-resource registry is included. Unsupported storage
or missing provenance also requires reconciliation.

Preflight performs reads on the selected edge, DNS and guest fields. The before
hook restores only recorded TRA CA/hosts fields; it never retires TRA. The after
hook restores ordinary files/metadata and exact DNS records, removes unchanged
deployment-created certificate lineages and validates/reloads nginx. Verify
checks the prior applicable state. Every mutation rechecks its current selected
fields; later edits, renewed certificates and added lineage files block cleanup.
Before certificate deletion, a protected `nginx -T` read must also establish that
no current nginx configuration still references the selected named lineage,
following the [Certbot deletion procedure](https://eff-certbot.readthedocs.io/en/stable/using.html#safely-deleting-certificates).
Only the selected `/etc/hosts` entry is recorded/restored. New directories with
runtime-created children remain, and the shared nginx include parent remains;
cleanup never recursively removes those directories or neighboring data.

Native modules handle ordinary file, metadata, service and XML operations.
Coreutils `stat` supplies the SELinux context absent from builtin stat's return
data. `rmdir` supplies nonrecursive empty-directory removal; `file: absent`
would recurse. The existing certbot client removes only its verified exact named
lineage; no certified module drives that existing client. The existing GoDaddy
v3 API remains necessary because the checked certified/native collections do not
provide its record interface. These small native commands/API tasks introduce no
custom runtime helper or new dependency. Previous authentication file bytes stay
only in the protected receipt; certificate private keys are never copied into it.
The temporary SSH key stays in the outer hook's owner-private invocation scratch,
whose `always` cleanup also covers a failed owning hook.

Run the owning source fixtures with the existing core 2.20 EE and the declared
`community.general` 13.5.0 collection:

```sh
python3 -m unittest discover -s tests -p test_infra_lifecycle.py -v
```

They use only owned temporary files and a local DNS fixture. They check actual
native before/applied capture, file and hosts-entry restoration, later-edit
refusal, preservation of runtime children, exact DNS reversal/repeat, complete
certificate-lineage capture/guards, VM XML identity capture and receipt merging.
They do not establish live DNS permissions, certbot deletion, nginx reload,
guest retirement or a complete AAP deployment/removal run. Authorized deployed acceptance remains separate from source verification and publication.

Recorded source checks used core 2.20.10, Python 3.12.15 and the installed
`community.general` 13.5.0:

- The initial consolidated infrastructure suite passed 32/32 in 115.894 seconds;
  later registry/provenance/domain changes received focused native checks.
- Final domain/provenance composition passed three methods in 37.637 seconds.
  The actual shared model accepted three valid created/owned/unowned outputs
  and rejected three contradictory proofs. Earlier focused checks covered
  cumulative evidence, exact NICs, provider mismatch and completion membership.
- Infrastructure/four hook syntax checks passed, with the changed entrypoint
  checked again after the guards. Earlier strict production lint passed 19
  selected YAML files; that full lint/suite was not repeated after the final
  registry changes. Final affected YAML/Python parsing and whitespace passed.

The initial prior-state `nginx -t` guard has syntax coverage but no execution
fixture or real nginx acceptance. No live DNS/certbot/nginx/guest retirement,
complete combined removal, recreation or formal review ran for this feature.
The [decision history](design_decisions_history.md) retains intermediate evidence
and pending implementation/publication references.

## Project labels — source 2.7.1

The user selected `aiops_selfhealing` as this project's AAP label on 2026-12-13.
Use it on all owned job templates, workflow job templates, inventories and
schedules where those objects exist. Existing active template definitions already
use this label; the private companion now also declares it on its
2 owned inventories. Supersede older project labels on editable objects without changing
workload behavior, inventory values, schedule timing or enabled state. Historical
job records and archived configuration remain historical evidence.

Inventory `labels` lists are declarative metadata: the pinned certified inventory
module does not expose that association. The coordinated AutoDeploy label-association
step must consume those lists; a standalone CoP inventory apply alone does not
apply them. This source update creates no missing AAP objects or schedules.

The current public **2.11.1** and private **0.18.2** pair retains the project label.
Actual target selections, label application and readback results are recorded
separately in the private companion. No live label application or workload execution is claimed
by this source preparation. See the [decision history](design_decisions_history.md)
for the approved scope and verification limits.


The lean rewrite began on 2026-12-03/04 (the 1.8.1 code was in
`archive/` until commit `d50add1` and stays in the Git history).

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
  no allow-list). The session is watched live with Command Center NG
  at its versioned HTTPS browser origin, `ccng-aiops.vXY.<zone>`. The existing
  nginx reverse proxy forwards that deployment name to the demo host.

## Continue from the repositories

Start here, then read the current [decisions](design_decisions_history.md),
[remaining work](TODO.md) and the private companion's README and decision
history. Owning Git repositories and established protected credentials are the
recovery baseline. Restoring transcripts, the old Beads database or a shared
Dolt service is not required for project understanding. Beads remains the live
tracker; its historical task state is not deployment authority.

- Public **2.6.0** and private **0.14.0** introduced the AIOps-owned TRA entrypoint.
  The current shared preparation and separate MCP jobs still need live AAP
  module, API, permission and repeat-deployment checks. Earlier successful rebuilds
  used the preceding path. Consult private evidence before describing a target
  as deployed, accepted or recreatable.
- Obtain the private companion and its established external Vault/AAP credential
  bindings. Shared automation identities, subscription/DNS/Git/Hub inputs and
  the target AAP connection come from private AutoDeploy CaC; CCNG owns its
  installer and Codex login input. Missing protected access is a prerequisite
  gap, not permission to generate replacements or copy another target's login.
- Apply the selected target binding and AAP objects, then synchronize projects
  and Git inventory before the [deployment sequence](#deploy). Inventory data
  updates and AAP-object application are different operations. Preserve the
  separate, unsynchronized website inventory required for fast EDA recovery.
- Require real website fault/recovery tests, the independent alarm-only agent
  scenario, normal TLS/MCP checks and protected browser acceptance. A build,
  handshake, running process or accepted launch alone does not establish them.
  This documentation update performs none of those live operations.

**Related owners:** [AutoDeploy](https://github.com/kvegh/aap-autodeploy-configascode)
provides general VM jobs; [CCNG](https://github.com/kvegh/command-center-ng)
installs on an existing guest. The separately owned, private
`Setup-Agentic-Dev-Environment` repository supplies `playbooks/tasks/tra-common.yml`
to both launchers. AutoDeploy owns development CaC and AIOps owns automation
CaC. Each launcher retains its guest selection, workspace and authentication.
Persistent Git keypairs have one Vault-encrypted source in private AutoDeploy,
referenced by consumers and reused on rebuild; registration and protected
credential availability remain prerequisites. AutoDeploy's
base installs fail2ban and the SSH jail; nginx jails belong to their website
use case. The lean AIOps source currently declares no nginx jail. Its removal
of old per-session jail toggling is not proof of a replacement jail deployment;
resolve that separate coverage gap before promising it.

## Approved host-role separation

The user approved keeping the demo automation host under AIOps, colocated with
its matching AAP instance and hosting CCNG for local sessions. Development uses
a separate, recreatable host at its selected placement and its own CCNG browser
origin. Recreate it through Infrastructure as Code (IaC) and required
information in the project repositories; no recurring backup or full-chat
restoration is the baseline. Public repositories contain only public-safe
information; sensitive project knowledge belongs in private companions, with
secret values encrypted under the existing rules. Keep deployment-specific
acceptance status and runtime receipts in the private companion. Acceptance
must include protected first sign-in, website recovery and the Claude recovery
session displayed in CCNG. Distinguish existing-guest verification from fresh
VM recreation.

New CCNG deployments use `main`. This supersedes the earlier 2.x-branch
selection. The CCNG project owns its deployment automation. An existing
installation is upgraded only through its separately authorized deployment.

Retire CloudCLI from AIOps only after clean CCNG redeployment on the NEW demo VM
and successful AIOps demo functionality testing with it. Preserve its existing
code and runtime until both conditions hold. See the
[decision history](design_decisions_history.md#separate-demo-automation-from-development--2026-12-08-cet).

**Provisioning ownership:** Base provides generic definition, VM deployment and
RHEL configuration jobs. AIOps retains each saved definition in its private CaC
and passes only required non-secret definition fields and exact-name selectors.
The ordinary prerequisite excludes TRA. The later **AIOps - Deploy TRA** job
requests the narrow prerequisite path, then existing application jobs. The
vendor appliance retains its existing owning installer; CCNG receives an
existing prepared target. Development setup remains separate from AIOps.

The configured VM `name` is its actual libvirt, DHCP and disk identity. An optional
`inventory_alias` adds the same host to an in-memory group for application plays;
it does not create a second VM or inventory host. The private CaC renders the
corresponding target name into the AAP inventory at apply time, so later jobs
using logical host `tra` need only their normal connection credentials. Apply
that inventory binding before running the deployment workflow. Existing guests
are preserved; changing source neither renames nor resizes them.

## Architecture

```
            redhat.vXY  zabbix.vXY  CCNG origin      (public DNS, Let's Encrypt,
                 |           |          |          nginx on the hypervisor;
                 |      Basic auth  Basic auth     zabbix/ccng behind Basic auth)
  hypervisor ----+-----------+----------+-------------------------------------
   nginx: website (static, /api/panic -> GitLab webhook of the fault JT)
   libvirt network "internal" (DHCP reservations, DNS <name>.<internal domain>)
     |-- zabbix       Zabbix 7.4 vendor appliance, configured by CaC
     |                (webhook media type -> AAP Event Stream, Basic auth)
     |-- demo VM      Claude Code, linux-mcp, Zabbix MCP, CCNG (+ Codex)
     |                (versioned VM identity, logical application target tra)
     |-- testserver1  monitored RHEL VM (Zabbix agent 2)
     '-- AAP VM       Event Stream -> rulebook activation -> job templates
```

The AAP MCP server listens on port 8448 of the AAP VM only (the hypervisor
publishes 443), with an AutoDeploy CA certificate for the AAP's public name.
The TRA job explicitly selects preparation in `aap-infra.yml` to trust the
AutoDeploy CA and resolve
the AAP's public name to the AAP VM's internal address (`/etc/hosts`);
Claude Code gets the CA through `NODE_EXTRA_CA_CERTS` in its user settings.
Claude's permissions (dontAsk, MCP allow list, deny list) are in the agent
account's user settings too: Claude Code ignores the allow rules of an
untrusted workspace, and headless runs never show the trust dialog.

Fresh CCNG 2.x and AIOps share the selected service account and managed layout. The private
inventory defines `claude_workspace_root` as `/home/<service-account>/ccng-wd`,
`claude_config_dir` beneath it as `claude`, and `claude_workspace` beneath
`projects`. Deployment writes `settings.json` to `claude_config_dir`; both the
MCP handshake and EDA-launched Claude set `CLAUDE_CONFIG_DIR` to that same path.
This preserves the existing provider, model, credentials and MCP permissions.
It prepares a fresh guest; it does not migrate an existing profile or sessions.
CCNG's source project and `command_center_revision` must both select `main`;
the retired `2.0.0-beta` branch is unavailable.

Shared Setup uses `loginctl` to keep the account runtime available after logout.
Linux MCP uses `ssh-keygen` to create its dedicated key at the existing custom
path only when absent. A native inventory read supplies the Linux guest public
host key for strict checking by the MCP client. The infrastructure SSH options
still disable host-key verification. The hostname check alone cannot establish
independent trust in that connection.

Each service uses `claude mcp get` for its own connection. The native CLI tests
the selected project, user permissions and transport together. A nonzero exit
or a missing or ambiguous Connected status fails the job. The diagnosis command
also preserves the agent session and structured result. The certified modules
do not expose these Claude interfaces.

Offline layout regressions run with the project's core 2.20 execution environment:
`python3 -m unittest discover -s tests -p test_claude_layout.py -v`.
The test-only Python uses native Ansible Templar to render actual task values
with generic inputs, which ordinary syntax checks do not render. It uses the
existing standard library, PyYAML and Ansible core; it is not a runtime helper.
These checks do not establish login, MCP reachability or CCNG session visibility.
After deployment, require the normal three-server MCP handshake, the deployed
website functional test and automatic agent-down recovery. Browser first sign-in
and user-confirmed CCNG session visibility remain separate acceptance checks.

Rulebook: [`extensions/eda/rulebooks/aiops.yml`](extensions/eda/rulebooks/aiops.yml).
Webhook script (the one accepted 20-line exception to "no scripts"):
[`playbooks/files/zabbix-event-stream.js`](playbooks/files/zabbix-event-stream.js);
Zabbix's shipped EDA media type sends no credentials, so it cannot post to an
authenticated Event Stream.

## Playbooks

| Playbook | Job template / runner | Purpose |
|---|---|---|
| `deploy-infrastructure.yml` | Deploy External Prerequirements: aiops_selfhealing | Protected owner/input checkout, exact target/tag admission, native infrastructure execution and cleanup |
| `aap-infra.yml` | owning prerequisite child | Shared Base jobs for selected RHEL guests, appliance and frontends. The TRA tag selects only TRA preparation and shared Setup. |
| `deploy-tra.yml` | AIOps - Deploy TRA | Wait for preparation, mandatory AAP MCP, selected optional jobs and CCNG in order |
| `deploy-zabbix-appliance.yml` | imported by `aap-infra.yml` | Vendor appliance VM, shared automation account/key/sudo, root-password rotation and frontend wait |
| `zabbix-config.yml` | AIOps - Configure Zabbix | Zabbix CaC: Admin password, host group, hosts, website check, webhook, action, read-only MCP user |
| `zabbix-agent.yml` | AIOps - Deploy Zabbix Agent | Agent 2 on testserver1; also the repair Claude finds |
| `demo_website.yml` | AIOps - Enable / Disable Demo Website | Button page or placeholder, button webhook target, arming |
| `inject_website_fault.yml` | AIOps - Simulate Website Outage | Button target: disarm, move the content aside |
| `restore_website_content.yml` | AIOps - Restore Website Content | EDA remediation (no AI) |
| `arm_demo_button.yml` | AIOps - Arm Demo Button | EDA action on the recovery: fresh nonce |
| `claude-mcp.yml` | AIOps - Deploy Claude and MCP | Configure Vertex AI, permissions and the deploying AAP connection |
| `claude-mcp.yml` | AIOps - Configure Linux MCP | Configure and check the selected Linux connection |
| `claude-mcp.yml` | AIOps - Configure Zabbix MCP | Configure and check read-only API access |
| `claude-analyse-fix.yml` | AIOps - Run Claude analyse and fix | EDA-launched Claude run, report, AAP jobs, Zabbix recovery |
| `functional-test.yml` | AIOps - Functional Test | Website scenario end to end (below) |
| `zabbix-legacy.yml` | by hand | TEMPORARY: legacy Zabbix copy as reference (see below) |

The ordinary Disable-job correction is implemented and published in **2.6.1**.
The Disable job removes only the selected website's exact webhook include
before checking nginx. The placeholder then has no configured AAP webhook
upstream. Enable recreates that include from its current target. Shared website
content, credentials and other environments' includes are retained. The generic
VM retire job and AAP instance retire job do not currently invoke this Disable
job or provide an AIOps frontend decommission hook; automatic full frontend
cleanup is explicitly **deferred**. No cross-owner retirement hook or new cleanup
contract is implemented. Disabling a website is not a claim that its VM/AAP has
been retired.

Focused source check, using the existing core 2.20 execution environment:
`python3 -m unittest discover -s tests -p test_website_disable_cleanup.py -v`.
The test-only Python uses native Ansible on the actual cleanup task with owned
temporary files to check exact-name isolation, repeat safety and enabled-state
preservation. It adds no runtime helper or dependency. These fixtures do not
replace authorized live nginx/website acceptance.

Shutdown and removal of the VMs (zabbix, `tra-aiops-<vXY>`, testserver1)
are AutoDeploy's generic job templates on every AAP since 2.3.0 (user
decision 2026-12-09; replace the former "AIOps - Destroy VMs"): "AutoDeploy -
Shutdown VMs" and "AutoDeploy - Retire VMs" with use case "AIOps
self-healing" and the VM names or `all`. Retire unregisters the RHEL VMs
from Red Hat, then removes VMs, disks, DHCP entries and AAP inventory hosts;
the deployer creates them again. VM lists: `aiops_infra_rhel_vms` and
`zabbix_appliance_vm` of the private `aap-infra/` (catalog `vm_variables`).

Collections: [`collections/requirements.yml`](collections/requirements.yml)
(certified first, community where no certified module exists; resolved
through the target AAP's hub). containers.podman comes from Galaxy: it is
not Red Hat certified.

Website vhost on the hypervisor (`templates/website-vhost.conf.j2`): two
nginx shared memory zones, `<site>_panic` (rate limit of `/api/panic`) and
`<site>_cache` (the round's webhook answer, in `/var/cache/nginx/<site>`,
created by `aap-infra.yml` because the RHEL nginx package ships no
`/var/cache/nginx`). Every run of `aap-infra.yml` and `demo_website.yml`
tests the config with `nginx -t` and then reloads nginx gracefully, so a
config left unloaded by an earlier failed run becomes active on the next run.

## Deploy

1. Deploy the CCNG use case to the selected AAP. It supplies **Deploy Command
   Center NG**, which installs software onto an existing target.
2. Select `aiops_selfhealing` and one registered AAP in **Deploy defined UseCases
   to AAP**. The deployer applies prerequisite CaC, starts its target-local
   infrastructure job and waits, then applies AAP configuration and content.
   Shared Base jobs prepare deployment RHEL guests; AIOps retains its vendor
   appliance and frontend installation. TRA is excluded from this first stage.
3. Run **AIOps - Deploy and test** on that AAP. The existing project/inventory
   synchronization, agent, website, Zabbix, runtime TRA and functional-test
   sequence remains. The TRA step provisions only TRA through the narrow
   prerequisite path, then runs the selected MCP jobs and CCNG once. The existing order
   makes the website healthy before Zabbix begins its check.

After a content rerun that recreates the Event Stream (new URL), run
*AIOps - Configure Zabbix* again.

## Deploy only the TRA

Run **AIOps - Deploy TRA** on the selected, configured AAP. Before provisioning,
the job checks the `tra` inventory host and **Deploy Command Center NG**.
The inventory and installer must agree on the service account from CaC.
The installer must set `command_center_user` in its saved extra variables and disable the
variables prompt. If a check fails, correct the owning configuration, apply
it and synchronize the inventory. Do not pass an account override.

The existing **AIOps AAP API** credential launches the target-local prerequisite with
`tags: aiops_tra_prepare` and the selected `deployment_version`. It verifies
the prerequisite's fixed target and launch form first. The prerequisite reads
its saved private guest and uses the shared Base jobs for that exact guest.

1. The controller loads `inventory/group_vars/claude_tra.yml` from the private
   AIOps checkout. It checks the account again so a stale inventory cannot
   hide a different saved value. It checks the AutoDeploy access file before
   provisioning. It downloads only `playbooks/tasks/tra-common.yml` from the
   pinned private Setup commit with the existing reader. It checks SHA-256
   before provisioning. Redirects receive no authorization header. The
   prerequisite removes the file with its private checkout. On the selected
   RHEL 9 guest it checks the hostname and account, applies CA trust and host
   resolution, then prepares Git, Podman, the user runtime and pinned Claude CLI.
2. **AIOps - Deploy Claude and MCP** sets up the provider and permissions.
   The required AAP MCP endpoint comes from the deploying AAP. The job checks
   the gateway against the selected deployment and the protected API credential.
3. **AIOps - Configure Linux MCP** runs when `tra_linux_mcp` is true.
   **AIOps - Configure Zabbix MCP** runs when `tra_zabbix_mcp` is true.
   Both switches are booleans set to true in AIOps CaC. Each job updates one
   service and preserves the other entries. A false switch skips configuration
   and leaves existing entries intact. Run the jobs in sequence because they
   update the same files. Zabbix uses its API and reuses the saved read-only
   token for the same endpoint. An ambiguous token or mismatched endpoint stops setup.
4. The parent reads the installer template again before it starts **Deploy
   Command Center NG**. A changed account stops installation. The parent
   supplies the selected inventory, limit and credentials without extra variables.

The AAP target remains rendered during private CaC application. CCNG keeps its
existing AIOps inventory, TRA limit, guest Machine credential and Codex-login
credential. No credential source, token scope or role grant is added here.
Standalone TRA deployment does not launch the appliance, website, frontend
or ordinary deployment-guest stages. No VM map containing a private key or decrypted runtime file
crosses a persisted launch boundary.

Each child ID and template name is reported without private arguments. A child
failure stops the sequence. No launch is automatically retried, and a wait timeout
does not cancel the external job: inspect the reported child before another run.
Source preparation does not establish a deployed result. This entrypoint needs
its own authorized AAP acceptance and the existing MCP/website/agent-recovery
checks on the selected target.

### TRA administrator access

Both TRA launchers use the same private AutoDeploy file,
`credentials/access.yml`, encrypted as a whole file. The AIOps wrapper supplies the owner
checkout as `autodeploy_secrets_dir` to the native child. Shared Setup reads
the file on the controller. The prerequisite checks the private AIOps
automation and service logins against `host_automation_user` and
`tra_service_user` before provisioning. No extra launch input is needed.
Before provisioning, the TRA path rejects a missing file or a file symlink.

In AutoDeploy, `tra_admin.name` selects a personal wheel member in
`host_users`. Keep this account separate from `host_automation_user` and
the service account. Select the laptop public key from that user's `host_authorized_keys`
list in `tra_admin.public_key`. Setup uses the existing
`ansible.posix.authorized_key` dependency. The passwordless sudo rule in
`host_wheel_sudo_rule` applies to **all wheel members** on the TRA.

For an authorized deployment test, verify the guest identity first. Sign in
as the selected user with the designated laptop key. Run `sudo -n id -u`.
Expect exit code zero and output `0`. Check the CCNG service owner.
Repeat the TRA job and check the same login and sudo behavior again.
These guest checks remain unverified.

### TRA control source tests

With the existing Python/PyYAML and Ansible core 2.20 execution environment:

```sh
python3 -m unittest discover -s tests -p test_tra_deployment.py -v
```

The test-only Python runs the actual control playbook through native Ansible.
Temporary Controller lookup/action substitutes return synthetic bindings and
record synthetic jobs because these checks must not contact AAP or launch work. They verify exact
selector-only inputs, child order, successful waits, failure/cancellation/launch
refusal, all four MCP selections, single CCNG execution and TRA exclusion from
ordinary provisioning. Local fixtures test the actual private input loader,
download checksum, tagged include and refusal of a wrong hostname or home.
They render the wrapper's routing context and read synthetic administrator
data from the owner checkout through a substitute shared task. They reject
a missing owner file and a link to the use-case checkout.
They also check the inventory and installer accounts, missing settings and
a template change during preparation. No alternative runtime framework or
controller collection is shipped. The substitutes do not verify the real
certified modules, API permissions, credentials or deployed behavior; those
remain live acceptance checks. No extra collection, tool or dependency is added.

## Prepare a fresh TRA for the AAP MCP server

Run **AIOps - Deploy TRA** for the complete runtime sequence. For an authorized
preparation-only repeat, launch **Deploy External Prerequirements:
aiops_selfhealing** on its fixed target with job tag `aiops_tra_prepare` and
matching `deployment_version`. This path first reconciles only the saved TRA
through shared Base jobs, then its CA trust, internal AAP hostname mapping
and shared account and CLI setup. It stops before configuring the MCP services.
It does not select ordinary deployment guests, the appliance or frontends.
Native TLS and SSH connection policy remain unchanged.

## Frontend authentication updates

Launch the same target-local prerequisite with job tag `aiops_frontend_auth`
and matching `deployment_version` to update only the protected frontend
authentication file. The owning input/target checks and private-file cleanup
still run. Shared VM jobs, appliance administration, DNS, certificates, vhost
changes and nginx reload are not selected. Nginx reads that authentication file
per request. Private AIOps remains the authority for the protected Basic
authentication records. The separate TRA-dev configuration in AutoDeploy
selects only the required record. This release does not rotate credentials.
Current filtered AAP execution and protected HTTPS sign-in need live verification.

## Zabbix appliance administration

Appliance deployment configures the same automation account, current public
keys and passwordless sudo policy as the other AutoDeploy VMs. These shared
inputs come from the AutoDeploy private configuration; no extra key pair or
per-VM root login is added to the generic shutdown job. The user explicitly
approved the matching `NOPASSWD: ALL` privilege on 9 December 2026.

The playbook uses a separate SSH inventory alias, preserving the existing
Zabbix HTTP API host and credentials. It first tries the final shared key and
sudo login, bootstraps through the vendor root login when necessary, verifies
shared access, and applies the stable vaulted root-password hash last. Root's
new password is generated once and stored encrypted in the private AIOps
repository, alongside its stable hash and encrypted bootstrap credential.
Guest administration runs after VM creation and also on an existing VM; it
reconciles the configured account, key set, file modes and sudo rule once on
every run, and does not replace that VM's disk.

The tested vendor appliance has Python 3.6.8, while the selected Ansible core
2.20 requires target Python 3.9 or later. Native account/file modules cannot
run there. Small `ansible.builtin.raw` tasks use the appliance's existing
account and file utilities; no Python or other package is installed. Commands
quote configured values, validate sudoers before installation, protect
credentials with `no_log`, and do not override the native SSH host-key policy.
See the [core support matrix](https://docs.ansible.com/projects/ansible-core/2.20/reference_appendices/release_and_maintenance.html#ansible-core-support-matrix)
and [raw module documentation](https://docs.ansible.com/projects/ansible-core/2.20/collections/ansible/builtin/raw_module.html).

Its existing domain-name read uses the installed `virsh` client without changing
provider state. `community.libvirt.virt` can also list domains; replacing this
read is a separate simplification candidate, not an asserted module capability
gap. This documentation patch does not alter that query or appliance behavior.

Run the bootstrap regression checks inside the existing Ansible 2.20 execution
environment from the repository root:

```sh
python3 -m unittest discover -s tests -p test_zabbix_appliance_bootstrap.py -v
```

These use synthetic values and shell-function stand-ins; they make no guest or
account changes. Live verification uses the normal AAP use-case infra job:
require shared-key login and sudo UID 0, rerun to check unchanged configuration,
and test guest shutdown through AutoDeploy. Use the existing protected CaC and
Vault credentials on the authorized test AAP. A completed offline check does
not establish live provisioning, root-password replacement or shutdown.
Automatic recovery after replacing the management key is outside this setup:
the vendor bootstrap password no longer works after root rotation.

Selected existing-appliance live acceptance passed: the normal infrastructure
repeat reported eight successful appliance tasks and zero changes or failures.
Independent strict SSH checks accepted the vaulted root password, rejected the
vendor default and confirmed shared-key sudo UID 0. The generic selected-guest
shutdown succeeded through the guest method without ACPI or forced power-off;
the original running state and application API readiness were restored. Guest
identities, all guest power states, selected persistent XML and network
configuration were preserved. Exact protected deployment receipts are in the
private companion. This verifies existing-guest password/repeat/shutdown behavior;
retirement, lost-key recovery and unrelated lifecycle cases remain separate.

## Demo

- Website: *AIOps - Enable Demo Website* before the session, open
  `https://redhat.vXY.<zone>`, press the button; *Disable* afterwards.
- Agent down (manual, takes minutes and a model call): stop `zabbix-agent2`
  on testserver1, watch the session in CCNG (the job output names it), the
  job ends with Claude's report, the jobs it launched and the Zabbix
  recovery. Watch only; do not type into the EDA-run session.

## Website updates

Website playbooks and `web/*.j2` are delivered by the same AAP project
checkout. Do not fetch a separate moving Git branch for page files: an older
playbook can otherwise receive incompatible newer assets. Apply the matching
private CaC, sync the code project, then run Enable through AAP.

Initial infrastructure and Enable/Disable share the small
`playbooks/tasks/website-edge.yml` task file. A website update therefore applies
its own vhost and cache/include directories without repeating VM, DNS,
certificate or other frontend provisioning. Host inputs are `website_hostname`,
`website_root`, `https_port`, `website_panic_rate` and `website_panic_burst`.
The optional `website_vhost_file` retains an existing vhost filename on upgrade;
its default is `/etc/nginx/conf.d/<website_hostname>.conf`.

The fault/recovery commands use guarded atomic moves of owned content; a
copy/delete sequence has different partial-failure behavior. Their local
`curl --resolve` probes retain the public hostname/SNI and real certificate
validation while connecting to loopback. Native `uri` does not expose that exact
resolve override. `nginx -t` validates the complete active configuration before
the existing graceful reload, including configuration written by an earlier
failed run. These commands do not introduce a separate runtime helper.

`.enabled` records whether the presenter enabled the website. `.armed` is the
short-lived nonce for one audience round. Disable removes both; nginx rejects
panic requests and hides the nonce when `.enabled` is absent, so even an
in-flight recovery job cannot reactivate a disabled endpoint. Monitoring stays
active against the healthy content page, preserving the approved lean design.
The recovery job re-arms only an enabled, healthy website.

A legacy AAP project may also serve other playbooks removed by the rewrite.
Do not repoint that shared project or EDA project without checking its other
consumers. A website-only upgrade must align its job configuration, native AAP
API credential and webhook/vhost together; changing an SCM branch alone is
not a verified migration.

## Functional test

Run `node tests/browser_polling.test.js` for the existing dependency-free
browser regression. It executes the actual page script with a small DOM/HTTP
harness because Ansible does not execute browser JavaScript. Node built-ins
are sufficient; no npm package or new test framework is required. This covers
outage/recovery display, repeat-round arming and same-round button races;
it does not establish deployed nginx, Zabbix or EDA behavior.

*AIOps - Functional Test* runs two rounds through nginx (POST of the
armed nonce to `/api/panic`). Each round requires the 404, EDA restore (200),
Zabbix recovery with a newer change time, a fresh nonce and exactly one
successful *Simulate Website Outage*, *Restore Website Content* and
*Arm Demo Button* job. Between rounds it runs Disable followed by a delayed
Arm job: content must remain healthy, `/armed` must return 404 and panic
requests must return 423. An `always` block runs Enable to restore the
starting state after that regression. The test intentionally interrupts the
demo website and must run against an authorized demo target with no audience
round in progress. A failed assertion/job gives a failed AAP test job; the
final PASS message appears only when all checks pass. The agent-down
scenario is a manual test. Run *AIOps - Deploy and test* after infrastructure
and CaC apply. Each MCP job checks the guest and its own connection before CCNG
installation. Repeat TRA setup on the same guest and check that all three
connections still work, the Linux key and Zabbix token are reused, and no
additional guest appears. Check the connections through the actual recovery
scenario. A successful handshake alone cannot verify remediation.
These checks do not replace clean CCNG browser/session acceptance and the manual
agent-down scenario required before retiring CloudCLI.

Website correction **2.2.1** passed the deployed regression on 9 December
2026 using source `bdb52d0` (implementation `07094a4`): two monitored
outage/recovery rounds, exactly one fault/restore/rearm job per round, and
Disable followed by delayed Arm. All nine scenario/lifecycle jobs succeeded.
The enabled starting state was restored. Target-specific receipts are in the
private companion repository. This verifies the website workflow; the separate
agent-down scenario and full infrastructure provisioning were not rerun.

## Configuration as code

Only code and generic examples live here; all configuration is in the
private companion repository `aiops-selfhealing-demo-secrets`:

- `aap-infra/`: VMs (names, MACs, reservations, sizes), Zabbix appliance
  image, website and proxied frontends; read by `aap-infra.yml`.
- `inventory/`: hosts and variables of the AAP inventory *AIOps Inventory*.
  AAP reads them through the inventory source *AIOps Inventory from Git* with
  update on launch, so a pushed value is used by the next job without a CaC
  apply. The selected demo VM name and login names are inventory-level CaC
  variables. Changing them requires a CaC apply. Keep Vault tags outside
  the Git inventory. The controller receives ordinary login variables.
- Website job templates (Enable/Disable, Simulate Website Outage, Restore
  Website Content, Arm Demo Button) start without any sync: they use the
  small CaC inventory *AIOps Website* (hypervisor only, no inventory
  source), and the project *AIOps Self-Healing* does not sync on launch.
  The deployer re-syncs the project on every run; after pushing playbook
  changes run the deployer or sync the project by hand.
- `usecase-infra/`: target-local prerequisite JT and its existing public project;
  infrastructure data stays in `aap-infra/`.
- `aap-content/`: AAP objects applied by the deployer (credentials,
  inventory + source, job templates, workflow, EDA objects, hub content).
- `env_variables.yml`: plain YAML with inline vault values (vault ID `cac`)
  for values with several readers; single-reader secrets are inline vault
  values in their credential definitions.

Values several use cases share (SSH key, DNS token, Red Hat registration,
GitHub tokens, the target AAP token) come from the AutoDeploy private
repository, never copied.

## Shared AutoDeploy inventory and source checks

The active infrastructure child reads the selected owner's native `inventory/`
hostvars, `credentials/access.yml` and `credentials/all_creds.yml` from the existing owner checkout.
It requires the target AAP's `vm_hypervisor` to match the unique CMDB owner.
The old `all.vars` file reader survives only in manual `zabbix-legacy.yml`;
that legacy entry is not part of this current-Base deployment path.

Use the existing Python/PyYAML and Ansible core 2.20 environment with the pinned
Controller collection. Run the focused source checks without a deployed target:

```sh
python3 -m unittest discover -s tests -p test_infrastructure_entry.py -v
python3 -m unittest discover -s tests -p test_autodeploy_inventory.py -v
python3 -m unittest discover -s tests -p test_shared_vm_jobs.py -v
python3 -m unittest discover -s tests -p test_tra_deployment.py -v
```

The entry fixture replaces only remote archive transfer and supplies a safe
local child. Actual archive unpacking, synthetic Vault decryption, owner
inventory, protected file permissions, native child invocation and cleanup run.
It covers full and narrow tags, wrong target/version, missing/ambiguous owner,
receipt refusal and child/download failures. It preserves unrelated files.

The selected-owner fixture executes actual native reader tasks. The shared VM
fixtures use temporary Controller lookup/action substitutes with actual caller
selection and guards. They cover saved fixed identity, existing guest reuse,
source/form drift, imported-host mismatch, full/runtime isolation and failed
stages. These Python fixtures are necessary to test native rendering and job
boundaries safely (necessity 7/10); they are test-only and ship no production
module, custom plugin, service or framework.

For authorized deployed acceptance, deploy the use case through the normal Base
job and verify the prerequisite starts before content. Check each exact guest's
three shared child outcomes, identity preservation on repeat, appliance/frontends
and unchanged **AIOps - Deploy and test** functional outcomes. Test the narrow
runtime path separately and verify a single CCNG installation on TRA. API/RBAC,
Hub collection preparation, new Base MAC admission and current-Base end-to-end
functionality remain unverified until these real jobs succeed. No dependency
installation or live operation is authorized by the source-test commands.

Earlier verification passed 11 entry cases, four owner-reader cases, nine
shared-VM cases and the original six TRA control cases. The expanded control
suite now passes 12 cases. The earlier strict offline production
lint passed 16 traversed files with no findings. The 20-method legacy lifecycle
suite initially had two obsolete role-structure assertions; both pass after
updating the same selection/order checks. Four unchanged XML/provider test
methods cannot complete because available local Python interpreters lack
`lxml`; their other failures are dependency errors, not an accepted result.
The other 14 lifecycle methods passed. No dependency was installed. This is a
source-verification gap, separate from the new entry's receipt-mode refusal.

The native argv and tag behavior follow the official
[core 2.20 command documentation](https://docs.ansible.com/projects/ansible-core/2.20/collections/ansible/builtin/command_module.html)
and [tag documentation](https://docs.ansible.com/projects/ansible-core/2.20/playbook_guide/playbooks_tags.html).
Native builtins and the existing certified Controller collection support this
caller; a custom runtime helper is unnecessary. The existing vendor appliance
community/raw capability decisions remain unchanged.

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

## Decisions (summary)

Full list with reasons: [`design_decisions_history.md`](design_decisions_history.md).

- Website scenario EDA-only; Claude only for the agent-down scenario, finds
  the fix itself; alarm context in the prompt, never the fix.
- Clean Zabbix 7.4 appliance configured with community.zabbix; custom
  webhook to the authenticated Event Stream.
- Claude watched with CCNG on the demo host, no output piping into AAP;
  legacy CloudCLI retirement follows the deployment and demo-test gate above.
- linux-mcp from Red Hat's image (pinned digest), Zabbix MCP from the
  pinned upstream source; no custom MCP code.
- Native credential types first, custom only where none exists; one vault
  (cac), inline values, secrets only in credentials.
- Inventory values from Git (inventory source, update on launch); AAP
  objects by deployer run.
- Content priority: certified/validated, then community, then raw API.

## Temporary

- `playbooks/zabbix-legacy.yml` and `zabbix_legacy_vm` (private
  `aap-infra/zabbix.yml`): the legacy production copy of Zabbix as
  reference for writing the Zabbix CaC, internal network only, outgoing 443
  blocked. Delete both once the Zabbix CaC is verified.

The excluded legacy playbook retains its existing `rclone` download, `virsh`
network-filter operations, `qemu-img` overlay creation and `virt-customize`
offline preparation. Its source comments explain their guards and original
capability choices. Links to this section preserve the manual-only boundary;
they do not verify those historical choices against the current Base runtime
or authorize revival, image changes or deletion.

Open items: [`TODO.md`](TODO.md). Deferred frontend user management, named-AAP
frontend retirement and presenter extras remain self-contained there after the
user-directed Beads transfer. Transfer is not implementation or live acceptance.
