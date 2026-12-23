# Design decisions history

## No guest firewall (2.23.0) — 2026-12-23 13:00 CET

User decision (2026-12-23, Beads ccng-wd-q40b), verbatim: "internal networks
and disconnected network VMs should have no firewall at all. The hypervisor
firewall protects."

Change:
- *AIOps - Deploy Zabbix Agent* no longer opens 10050/tcp with
  `redhat.rhel_system_roles.firewall`. That role also starts and enables
  firewalld, so it would have turned the guest firewall back on. AutoDeploy's
  "Configure RHEL OS" (2.13.0) stops and disables firewalld on testserver1.
- Appliance deployment stops and disables the vendor iptables service (Zabbix
  7.4 appliance documentation: "the appliance uses iptables with predefined
  rules"), with a small `raw` task because the vendor Python 3.6 cannot run
  `systemd_service`.
- `redhat.rhel_system_roles` is removed from `collections/requirements.yml`
  (no other use; the private CaC 0.26.0 drops it from its Hub list).

Agent choice: the appliance step runs last, after the root password step, as
the shared account with sudo.

Verification: YAML parse. Not run: "Deploy aiops_selfhealing Infrastructure",
*AIOps - Deploy Zabbix Agent*, functional test.
Implementation commit: `8f34d2c217589fbcbded9748127d29cc09fdcf6b`.

## Infrastructure job renamed; no automatic launch (2.22.0) — 2026-12-23 CET

User decision (2026-12-23, Beads ccng-wd-bzjy, AutoDeploy 2.11.0 / private
1.77.0): deploying a use case creates AAP objects only. The infrastructure
job of a use case is named **Deploy <catalog key> Infrastructure** and is
created, not launched, by **Deploy defined UseCases to AAP**. So the job
**Deploy External Prerequirements: aiops_selfhealing** is renamed to
**Deploy aiops_selfhealing Infrastructure**. An operator or agent launches
it explicitly before the AIOps jobs. The old job stays on existing AAPs
until deleted by hand (the deployer does not delete objects).
Changed: the comment of `playbooks/aap-infra.yml` and the README (job
name, deploy steps, frontend authentication update). No code change.
Verification: syntax check of `aap-infra.yml`; the unit tests show the
same 9 failures and 2 errors as before this change (unrelated).

Implementation commit: `0699d7c89030f7a431ce0c8e5bfc0fe28a749569`.

## Functional test covers the Claude scenario (2.21.0) — 2026-12-23 09:41 CET

User decision (2026-12-23, coordinator relay): *AIOps - Functional Test* must
also test the Claude self-healing scenario, not only the website scenario.

- New `playbooks/tasks/claude-test-round.yml`, included after the website
  rounds: checks that the agent trigger on testserver1 is OK, stops
  `zabbix-agent2` there (the presenter's fault), waits for the EDA-launched
  *AIOps - Run Claude analyse and fix* job and requires `successful`
  (`job_wait`, 1200 s), then requires the agent active and the Zabbix trigger
  OK with a newer change time. An `always` block starts the agent again.
- Agent choice: stop the agent directly with `ansible.builtin.systemd_service`
  delegated to testserver1, because no fault job template exists; this
  matches the manual demo. The alternative, a new fault job template, adds an
  AAP object for one task.
- Agent choice: the test checks the Zabbix recovery itself although the
  Claude job also checks it; a test should not rely only on the self-report
  of the system under test, and the newer change time proves the round.
- Agent choice: the scenario is always on (no switch); the user asked for it
  and nothing needed a skip.
- The play no longer sets `connection: local` (the implicit localhost is
  local), so the delegated tasks use SSH.
- Private CaC 0.24.0: the job template gets *AIOps Guest SSH* and a 2700 s
  timeout (was 900 s).

Verification: YAML parse and `--syntax-check` pass on ansible-core 2.14.18.
No unit test covers the functional test structure. Live run pending.
Implementation commit `699d9586aa87cc819794b5ceb54be9c187194b12`; private CaC `bb39fc4cf02cd989ea45134f2c92b37e3437e27d`.

## Deploy TRA launched as a workflow (2.20.0) — 2026-12-23 02:50 CET

User decision (2026-12-23, coordinator relay): the TRA use case turns
"Deploy TRA" into an AAP workflow; "Setup Claude agent" and "Setup Codex
agent" run as parallel nodes after the new job "Deploy TRA VM"
(ai-dev-environment 0.3.0).

- `playbooks/deploy-tra.yml` launches the workflow "Deploy TRA" with
  `ansible.controller.workflow_launch` (`wait: false`), reports the workflow
  job ID and waits with `ansible.controller.job_wait`
  (`job_type: workflow_jobs`, 7200 s). It fails unless the status is
  `successful`. The CCNG and MCP jobs are unchanged.
- Agent choice: launch, report, then wait, as for the other child jobs, so
  the ID is visible if the parent job stops. `workflow_launch` with
  `wait: true` would hide the ID until the end.
- `tests/test_tra_deployment.py`: the substitute covers `workflow_launch`; the
  test checks that Deploy TRA is launched as a workflow and waited for as a
  workflow job.
- Private AIOps CaC unchanged: it only names "AIOps - Deploy TRA".

Verification: the 8 TRA deployment tests pass on ansible-core 2.14.18 with
the known local shim (job IDs compared as text, temporary copy outside the
repository). The core 2.20 run and a live run remain open.
Implementation commit `98483a4f71f292c8e3538551236990e5a7c41279`; TRA runtime `0f389f12af90e03f88fec094c87fb1c495fa59f0`.

## Basic Auth logins of the AIOps frontends (2.19.0) — 2026-12-22 CET

User decisions 2026-12-22 (coordinator relay; exact time unavailable):

- AIOps adds its two extra users (names in the private CaC only) to
  `/etc/nginx/tra-aiops-vXY.htpasswd` after the CCNG publication, in the
  *AIOps - Deploy TRA* chain; idempotent; skip with a visible message while
  the values are missing.
- The Zabbix vhost keeps Basic auth with its own AIOps login file.
- The website `redhat.vXY` has no Basic auth.
- The CCNG publication owns no logins (CCNG 2.5.1); AutoDeploy stage 52
  installs the hypervisor login (AutoDeploy 2.3.0).

What changed: `playbooks/deploy-tra.yml` gets a last play on the hypervisor
that adds each line of `aiops_tra_extra_htpasswd` with `lineinfile` (keyed
by user name, `create: false`, other lines stay). The website vhost template
already had no Basic auth in this source, so no template change was needed;
the misleading comment in `playbooks/aap-infra.yml` now says that only the
Zabbix frontend uses the AIOps login file. README and TLDR updated.

Agent choices: the extra lines reach the job through a new credential type
and credential **AIOps TRA extra logins** in private CaC 0.23.0 (secrets reach
jobs only through credentials; the same pattern as the removed CCNG proxy
logins credential); the play runs after the MCP jobs at the end of the
playbook, not between the CCNG and MCP jobs, to keep the existing play
unchanged; `create: false`, so a missing CCNG login file fails visibly.

Validation: YAML parse; `ansible-playbook --syntax-check` with stub
collections. `tests/test_tra_deployment.py` fails with 9 failures before and
after this change (pre-existing fixture `StopIteration` in the synthetic
`job_wait`); not fixed here. No live run. If a live `redhat.vXY` still asks
for Basic auth, an older vhost is deployed; rerunning the website edge
rewrites it.

Implementation commit: `b9c2a01`.

## Modular TRA use case — 2026-12-22 CET

Release 2.18.0 (private AIOps 0.22.0). User decisions 2026-12-22 (exact times
unavailable); they supersede the open points of "Consolidate the TRA
deployment in AutoDeploy Base" below: the TRA is its own use case
(`ai-dev-environment`), not a Base job. Implementation commit: `0117547`
(private AIOps `d1c0871`).

- What changed: *AIOps - Deploy TRA* (name kept) now launches **Deploy TRA**
  with `tra_flavour: aiops`, then **Deploy and publish Command Center NG** with
  `tra_vm_name: tra-aiops-vXY`, then *AIOps - Configure Linux MCP* and *AIOps -
  Configure Zabbix MCP* (existing booleans). Each MCP job registers its server
  for Claude and for Codex (`CODEX_HOME/config.toml`; the prepared Codex task
  is now committed).
- Removed from AIOps: TRA provisioning (`aiops_tra_prepare` plays of
  `aap-infra.yml`), the pinned `tra-common.yml` download, CA trust and
  `/etc/hosts` for the AAP MCP, the Claude provider and AAP MCP setup
  (*AIOps - Deploy Claude and MCP*), the credential *AIOps Claude Vertex AI*
  and its type, and the AIOps publication of `ccng-aiops`. The website and
  Zabbix frontends and their Basic-auth file stay.
- Agent account: `ccng` (was `aiops`). Vertex AI settings come from the Base
  credential **AutoDeploy - Claude Vertex AI** through the TRA use case.
  analyse-fix and EDA keep working with that account; they need no Vertex
  credential of their own.
- The full user-level Claude deny list (`Bash`, `Edit`, `Write`, `NotebookEdit`,
  `WebFetch`, `WebSearch`) and `dontAsk` stay unchanged. The MCP jobs now write
  only this permission profile and keep the provider settings of the TRA use
  case.
- Required deployment order without a dependency mechanism: Base -> `tra` ->
  `command_center_ng` -> `aiops_selfhealing`.
- Delete *AIOps - Deploy Claude and MCP* and *AIOps Claude Vertex AI* only if
  nothing else uses them: checked; no job template, workflow, EDA object or
  other repository object uses them (one CCNG CaC comment mentions the job).
- Agent choice: the AAP MCP server name is a private inventory variable
  `claude_aap_mcp_server` (value `aap-mcp`) because the TRA use case was written
  in parallel; its actual server name is not yet verified.
- Agent choice: one small task file `tasks/tra-child-job.yml` (launch, report,
  wait) replaces four copies of the same three tasks.
- Agent choice: the guest-frontend code paths of `aap-infra.yml` (Base proxy
  for RHEL guests, old vhost handover) are removed, because no AIOps frontend
  targets a RHEL guest any more. The `ccng-aiops` record name stays the same;
  the CCNG use case publishes it.
- Agent choice: the MCP jobs no longer check the AAP MCP server or the Vertex
  settings before they run (the TRA use case owns and checks them).
- Not done: live deployment and the core 2.20 test run; migration of an
  existing TRA with the old `aiops` account (deploy a new TRA instead).

## Consolidate the TRA deployment in AutoDeploy Base — 2026-12-22 CET

Approved design (user decisions 2026-12-22, exact times unavailable). Not
implemented yet; the agent recorded it before implementation.

- Problem: the development TRA (AutoDeploy) and the AIOps TRA (AIOps) install
  Claude, Codex and the MCP servers on separate paths. tra-dev runs the Setup
  repository as a nested `ansible-playbook`; AIOps keeps its own MCP jobs and a
  pinned copy of a Setup task file. Both already use the same Base VM jobs.
- Jobs: Base keeps "Deploy RHEL VM" and "Configure RHEL OS". A new shared TRA
  deployment job in AutoDeploy Base ("it is a basic service") starts, in order:
  the selected agent jobs, then "Deploy Command Center NG", then the Base jobs
  "Publish DNS A record" and "Publish HTTPS reverse proxy".
- Agent jobs: two new job templates in AutoDeploy Base, one for Claude and one
  for Codex (names not chosen yet). Each installs its agent and registers the
  AAP MCP for it. Each TRA selects which agents it gets. This replaces the
  same-day idea of one `Setup_AI_Agents` job.
- The agent code moves out of Setup-Agentic-Dev-Environment ("they should not
  have been in Setup in the first place").
- "Deploy Command Center NG" stays software only, so that other users can
  deploy CCNG without our environment. Public DNS and HTTPS are a step of the
  TRA deployment. Names: `ccng-aiops.vXY.<zone>` and `ccng-dev.vXY.<zone>`
  (replaces `ccng.vXY`; the old record must be retired).
- The AIOps use-case deployment keeps Zabbix, testserver1 and the websites,
  and then adds the Linux and Zabbix MCPs (proposal: start the MCP containers
  once, register them for each installed agent). Order: TRA deployment, then use
  case, then its MCPs. The use case does not create the TRA.
- Codex logins: one per TRA, because a token refresh on one machine can
  invalidate a shared copy. The AIOps login lives Vault-encrypted in AIOps CaC,
  the development login in AutoDeploy CaC. A deployment restores a login only
  when the TRA has none. An expired login needs a manual login and a new
  vault value.
- Rejected alternatives: TRA job in Setup-Agentic-Dev-Environment; DNS/HTTPS
  inside the CCNG installer (an earlier answer the same day, superseded);
  one shared Codex login; both logins in CCNG CaC.
- Still open: agent job names; whether Codex on the AIOps TRA needs the MCP
  servers before the Codex job exists (prepared, uncommitted AIOps change);
  the retire path of the new jobs.

## Stable website alias verified live — 2026-12-22 19:36 CET

- **Live check (read-only, public DNS and HTTPS):** the old A record is gone.
  `redhat.<zone>` is a CNAME to `redhat.v56.<zone>` (TTL 600, Google and
  Cloudflare resolvers). Both names return HTTP 200 for `/` and
  `/content.html` with a valid certificate whose names are the alias and the
  versioned name. `/armed` returns 404: the site was in the disabled state.
- **Not verified:** who deleted the A record and which job published the
  CNAME (not visible from here); a panic-button round through the alias.
- Documentation only.

## Register the MCP servers at Claude user level — 2026-12-22 CET

- **Finding:** CCNG starts each agent in its own folder under `projects/` (for
  example `projects/mcptest2`). The 2.15.0 link `projects/.mcp.json` therefore
  had no effect; the `projects/CLAUDE.md` link does work, because Claude reads
  `CLAUDE.md` from parent folders.
- **User decision (2026-12-22):** "For now we go with user level. The
  credentials review and rotation is on the todo anyway." Accepted: every
  Claude agent of the account can use the AAP MCP server with its admin token.
- **Change (2.17.0):** `claude-mcp.yml` keeps the project `.mcp.json` as the
  managed source and registers the selected server also at user level with
  `claude mcp add-json --scope user` (native CLI; no module exists), only when
  the user-level definition differs. The `.mcp.json` link is removed; the
  `CLAUDE.md` link and the `.gitignore` entry stay.
- **Validation:** YAML parse and `--syntax-check`; live run on aap27-v56 follows.

## Install the Zabbix agent from a mirror — 2026-12-22 CET

- **Finding (confirmed):** from testserver1, repo.zabbix.com took 15.6 s for the
  TLS handshake or timed out after 60 s, while other HTTPS sites answered in
  well under 1 s. During the agent-down demo, Claude correctly launched
  *AIOps - Deploy Zabbix Agent* twice (Jobs 282 and 286 on aap27-v56), and both
  failed at "Install zabbix-agent2" ("all mirrors were already tried"), so
  Job 278 — AIOps - Run Claude analyse and fix failed.
- **User decision (2026-12-22):** use a faster repository ("can we use a faster
  repo?", "investigate and fix"). Measured: mirrors.aliyun.com/zabbix 1.1–1.8 s
  for the release, stable, third-party and tools repositories and the key.
- **Change (2.16.0):** new play variable `zabbix_repo_base` (default
  `https://mirrors.aliyun.com/zabbix`, Agent choice of mirror) for the key and the
  repository package; after the package is installed, every
  `/etc/yum.repos.d/zabbix*.repo` is pointed at the mirror. gpgcheck stays on
  with the fingerprint-pinned key, so a tampered mirror fails verification.
- **Validation:** YAML parse and `--syntax-check`; live run follows on aap27-v56.

## Make the MCP servers and guardrails visible to CCNG sessions — 2026-12-22 CET

- **Finding (confirmed on tra-aiops-v56, 2026-12-22):** CCNG runs with
  `WorkingDirectory=<workspace>/projects`, so its Claude sessions start there.
  The deployment wrote `.mcp.json` and `CLAUDE.md` only to
  `projects/aiops-selfhealing/`; Claude reads both only from the session's start
  folder, so CCNG sessions had no MCP servers and no AIOps guardrails. The
  user settings already approve the three servers by name.
- **User request (2026-12-22):** fix the deployment for future deployments
  (explicitly approved).
- **Change (2.15.0):** `claude-mcp.yml` links `projects/.mcp.json` to the
  project's file and adds a managed block to the workspace `.gitignore` that
  excludes `.mcp.json` (it holds the AAP token in plaintext);
  `tasks/claude-provider.yml` links `projects/CLAUDE.md`. Links keep one copy of
  each file; EDA-launched Claude still runs in the project folder.
- **Validation:** YAML parse and `--syntax-check` of `claude-mcp.yml` passed;
  a layout test was added. The test module needs ansible-core 2.20 and did not
  run on the review host. No live run.

## Download Zabbix agent sources with a longer timeout — 2026-12-22 CET

- **Finding (confirmed):** Workflow jobs 87 and 96 — AIOps - Deploy and test on
  aap27-v56 failed in Jobs 92 and 101 — AIOps - Deploy Zabbix Agent at "Trust the
  fingerprint-pinned Zabbix signing key": TLS handshake timeout to
  repo.zabbix.com. From both hypervisors the server needed 13–29 s for the TLS
  handshake or timed out (09:16–09:20 CET). `rpm_key` and the `dnf` URL install
  use a fixed 10 s fetch timeout that cannot be set.
- **Change (2.14.4, patch, agent choice within the approved fix scope):**
  `get_url` downloads the key and the repository package (60 s timeout, 3
  retries); `rpm_key` and `dnf` then use the local files. Existing files are not
  downloaded again. The external server speed cannot be fixed here.
- **Alternative not taken:** define the repository with `yum_repository`
  instead of the vendor release package (larger change).
- **Verification:** syntax check; unit test results unchanged. Live: see the
  next rerun of AIOps - Deploy and test.

## Wait for the appliance SSH service before guest setup — 2026-12-21 CET

- **Finding (confirmed):** Job 6 — Deploy defined UseCases to AAP on aap27-v56
  failed in child Job 9 — Deploy External Prerequirements: aiops_selfhealing.
  The new Zabbix appliance VM started 21:47:12 CET; the frontend wait ended
  21:47:43; the first SSH login one second later got "connection refused" on
  port 22. About 25 minutes later sshd answered normally (OpenSSH 8.0). So
  sshd was not missing; it started after the frontend. Why the appliance starts
  sshd later (for example first-boot host key creation) is not verified.
- **Change (2.14.3, patch, agent choice within the approved fix scope):** wait
  for port 22 with the `OpenSSH` banner from the job's own network position
  before the first guest login, with the existing infra wait timeout. sshd and
  the appliance stay as shipped. Test added for the wait.
- **Verification:** the new test's check passed standalone; the full test
  module needs core 2.20 (not available here).
- **Live result (2026-12-21 22:23 CET):** rerun Job 26 — Deploy defined
  UseCases to AAP (aap27-v56) → Job 28 passed the SSH wait and the full guest
  setup (bootstrap, shared key with sudo, root hash). Job 28 then failed at
  Job 43 — Publish DNS A record (`redhat` alias): an address record exists at
  the alias name, as recorded in the 2026-12-21 10:24 entry. Documentation only.

## Live deployment attempts recorded — 2026-12-21 CET

- First live runs through the current launcher fixed three Define new VM input
  mismatches (2.14.0–2.14.2). A later failure inside Base **Deploy defined VMs**
  stays unexplained (target log not readable). The user retired the test targets
  for a clean setup. Status, next steps and access gap: README, TODO and the
  private repository. Documentation only; no version change.

## Leave the website alias on retirement — 2026-12-21 10:24 CET

- **Decision (user, 2026-12-21; recorded 10:24 CET):** when the AIOps
  deployment is retired, the CNAME `redhat.<zone>` stays. It then points at a
  removed name until the next AIOps deployment moves it. Only one AIOps
  deployment exists at a time.
- **No code change:** Base `instance-retire.yml` deletes only A records with
  the version label, so it already leaves the CNAME (source review, not a
  live run).
- **Finding (agent, 2026-12-21):** public DNS still returns an A record for
  `redhat.<zone>` (legacy production website). Base **Publish DNS A record**
  stops on an A record at the alias name, so the first alias publication will
  stop until that record is removed. The removal is approved (2026-12-20) but
  not implemented or run. Documentation only.

## Expect Base's guest FQDN in the saved-guest comparison — 2026-12-21 CET

- **Finding:** rerun Job 128 (v49) → prerequisite Job 23 (v53) now passed
  Define new VM (AutoDeploy CaC commit `ff07a0b` "Define VM testserver1") but
  stopped at "Refuse a stale or redirected imported guest": Base writes `fqdn`
  into the guest record; AIOps compared without it. Confirmed from the committed
  Git record; Job 23 log not readable from here.
- **Change (2.14.2, patch):** add `fqdn: <name>.<owner internal domain>` to the
  expected record, matching Base `vm-definition.yml`. The existing `testserver1`
  record is reused. Tests updated (9/9 on core 2.14). Live rerun pending.

## Send Define new VM choice answers as text — 2026-12-21 CET

- **Finding:** rerun Job 125 (v49) failed again in prerequisite Job 17 (v53),
  now 8 tasks later, at the Define new VM launch. Inferred cause (Job 17 log not
  readable from here): with core 2.20 native types, memory and disk became
  integers; AAP compares multiple-choice answers with text choices.
- **Change (2.14.1, patch):** send both as text, as Base's own TRA-dev caller does.
- **Verification:** `test_shared_vm_jobs` 9/9 on core 2.14 (cannot show native
  integer behaviour). Live rerun pending.

## Match the current Define new VM form — 2026-12-21 CET

- **Finding:** the first live AIOps deployment (Job 124 — Deploy defined
  UseCases to AAP on aap27-v49, 09:17 CET) failed in its prerequisite Job 11 —
  Deploy External Prerequirements: aiops_selfhealing on aap27-v53. AutoDeploy
  commit `23154a5` (2026-12-20) renamed the memory input to `define_vm_memory_gib`
  and changed range choices to `<name> - <start>-<end>` lines. Job 11's own
  output was not readable from here (no v53 access); the cause is confirmed
  from source, not from its log.
- **Change (2.14.0, routine fix, commit `e255563`):** expect and send `define_vm_memory_gib`
  (saved MiB // 1024) and the exact `aiops - …` range line from the Base form;
  stop if that line is missing or not unique. Test fixtures updated.
- **Verification:** `test_shared_vm_jobs` 9/9 on core 2.14. Live rerun pending.

## Stable website alias through the shared DNS job — 2026-12-21 CET

- **Decision (user, 2026-12-20 and 2026-12-21):** `redhat.<zone>` is a CNAME to
  the website of the AAP being deployed; implement it in the shared Base DNS job
  and move an existing alias. Explicitly approved on 2026-12-21.
- **Change (2.13.0):** the website's Base **Publish DNS A record** launch passes
  `dns_alias_name` from private `aiops_infra_website.alias`; the appliance names
  do not. The website vhost lists the alias as a second `server_name`; the website
  certificate keeps its name and is expanded with the alias (`--expand
  --keep-until-expiring`, so a repeat run requests nothing). Website jobs read the
  alias from the host variable `website_alias`; without it the vhost is unchanged.
- **Agent choice:** expand the existing certificate instead of a separate alias
  certificate, so the vhost keeps one certificate path.
- **Verification (2026-12-21 09:15 CET):** syntax check with stub collections on core 2.14; the
  playbook's DNS launch, certbot argument and vhost expressions evaluated with
  and without alias, all passed; `test_autodeploy_inventory`,
  `test_shared_vm_jobs` and `test_website_disable_cleanup` passed. Core 2.20
  suites and a live run are still needed.
- **Commit:** implementation `79af72d`.

## SSH host certificates recorded as future work — 2026-12-21 CET

- **Decision (user, 2026-12-21 09:09 CET):** host-key verification moves to a future SSH
  certificate authority in AutoDeploy. AIOps keeps its current settings until then.
- **Change:** `TODO.md` entry only; no version change.

## Direct infrastructure entry on the AutoDeploy inventory, Base publish jobs, lifecycle removal — 2026-12-21 06:40 CET

User decisions (2026-12-21 CET, AIOps cleanup discussion; exact message
times not retained):

- Approved (rewrite A): the prerequisite job runs `playbooks/aap-infra.yml`
  directly on Base's **AutoDeploy** inventory. Removed: `deploy-infrastructure.yml`
  (owner/AIOps checkout download, nested `ansible-playbook`, CMDB owner lookup,
  custom cleanup). The owner hypervisor now comes from the AAP record
  (`vm_hypervisor`) in that inventory. Reason: Base already supplies this
  inventory with update on launch; the nested run existed only to rebuild it,
  and the job container is temporary, so no cleanup machinery is needed.
- Approved (B): DNS records use Base **Publish DNS A record**; the CCNG
  frontend on TRA uses Base **Publish HTTPS reverse proxy**. AIOps's own
  GoDaddy API tasks and the CCNG vhost are removed.
- Approved (item 3): all receipt/lifecycle reversal code is removed
  (`lifecycle-*.yml`, `tasks/lifecycle-*.yml`, receipt branches, its test).
  Use-case removal is not a current goal. This supersedes the deployment-only
  reversal decisions of 2026-12-13 for this repository.
- Approved (item 6): the README is shortened to current facts; earlier
  states stay in this history.

Agent choices (within the approved A/B scope, not separate user decisions):

- The prerequisite job gains the Base credential **AutoDeploy - Hypervisor
  SSH** (same automation account and key as before), replacing the temporary
  key file. Connections keep their existing direct addresses and SSH options.
- Only `credentials/all_creds.yml` is read from the AutoDeploy repository
  (one file through the contents API), not the whole archive.
- Base does not cover everything. Kept in AIOps: the Zabbix frontend vhost and
  certificate (the vendor appliance is not a Base inventory guest), and the
  website edge (no Base static-site job). Base's proxy requires
  `/etc/nginx/<guest>.htpasswd`; AIOps writes it from the existing frontend
  htpasswd value on every tag path.
- The CCNG frontend is published on the `aiops_tra_prepare` path, because TRA
  exists only after that path; the full path no longer publishes it.
- One migration play removes the CCNG vhost written by earlier AIOps releases
  (only a file with the old AIOps header) so Base can own that path. Delete the
  play once no hypervisor has such a file.
- The `aiops_tra_prepare` and `aiops_frontend_auth` tag contracts and the
  **AIOps - Deploy TRA** caller are unchanged.

Verification (ansible-core 2.14.18; the project's core 2.20 EE is not
available on this host): `--syntax-check` passed for all playbooks with stub
collections; `test_autodeploy_inventory` (rewritten for the new owner
selection, 4 cases), `test_shared_vm_jobs`, `test_website_disable_cleanup`
and the browser test passed. Three modules need core 2.20; with a local
import shim their pass/fail results equal 2.11.0. The core 2.20 run, the Base
publish jobs and any live deployment remain unverified. No AAP call.

Implementation commit: `c462330`; paired private implementation `9bdcfff`.

## Development logging switch, current CMDB owner match, legacy Zabbix removal — 2026-12-20 23:20 CET

User decisions (2026-12-20 CET, AIOps cleanup discussion; exact message
time not retained, recorded 23:20 CET):

- Approved: replace every fixed `no_log: true` in the job playbooks with the
  shared development switch `no_log: "{{ autodeploy_no_log | default(false) }}"`,
  following the workspace rule of 2026-12-20. The infrastructure entry passes
  the same switch to its nested child run, so one value controls both.
  The lifecycle playbooks are not changed here; their future is a separate
  pending user decision.
- Approved: remove the temporary `zabbix-legacy.yml` reference playbook and
  its private `zabbix_legacy_vm` setting. The Zabbix CaC acceptance of
  2026-12-11 met the documented deletion condition. Removing the source does
  not remove any existing legacy VM, disk or network filter on a hypervisor;
  that is not checked or done here.

Routine fix (agent, within the approved goal of deploying AIOps through the
current AutoDeploy launcher): the infrastructure entry looked for the target
AAP under `hypervisors.<owner>.aap_vms`. The current AutoDeploy CMDB lists all
VMs under `hypervisors.<owner>.vms` with `kind: aap` for AAPs, so the owner
match would always fail. The entry now uses that layout and requires
`kind: aap`. The inventory check in `aap-infra.yml` (`aap_vms` group with
`vm_hypervisor`) already matched the current inventory and is unchanged.

Verification: an Ansible core 2.14 check of the new owner expression passed
five synthetic cases and matched the real current CMDB. The local host has
only core 2.14 and no project collections, so the core 2.20 suites
(Claude layout, TRA, Zabbix bootstrap, lifecycle, entry fixtures) could not
run; their failures are identical to the unchanged baseline. Re-run the
suites in the core 2.20 EE. No AAP, deployment or live check.

Implementation commit: `01e0d9c`.

## Stable website alias to the single AIOps deployment — 2026-12-20 18:30 CET

User decision (2026-12-20 CET; exact message time not retained, recorded
18:30 CET): only one AIOps deployment exists at a time. The vXY version it
is deployed to selects its website name `redhat.vXY.<zone>`. The use case
also always publishes the stable alias `redhat.<zone>` as a DNS CNAME to
that name. Requested by the user; not yet implemented.

Second user decision (2026-12-20 CET, same conversation): the alias
replaces the legacy production website (its A record, pinned job templates
and hand-written vhost); that website ends.

Known consequences (agent analysis, not yet verified live): the vhost and
the Let's Encrypt certificate must also cover the alias, and the CNAME
replaces the alias's existing A record. Still open with the user: the alias
when the AIOps deployment is retired. No code, DNS, nginx or AAP change in
this entry.

## Keep improvements with the review evidence — 2026-12-18 10:25 CET

The user requested the AIOps findings in the existing review document if
available. Keeping the current findings above the dated assessment preserves
the evidence for earlier revisions and avoids a second improvement list.
The update distinguishes the 2.10.0 changes (`572b90a`) from the separate
collection merge and the outstanding target checks. Documentation only.
No runtime change, deployment or formal acceptance.

## Share TRA preparation and separate the MCP jobs — 2026-12-18 CET

The user selected a required connection to the AAP that deploys the guest.
Linux and Zabbix MCP are separate optional jobs. AIOps selects both for its
diagnosis scenario. TRA-dev selects neither. This supersedes the combined
three-service installation and the optional AAP URL override. Each service
can now be checked independently. The jobs run in order because they write
the same account settings and project file.

Public **2.10.0** and private **0.18.0** retain two launchers. Both use
private Setup **0.8.0** for the account, runtime and pinned Claude CLI.
Sharing these tasks avoids duplicate installers. Separate launchers preserve
the two guest identities, provider settings and credential boundaries.
Only the selected TRA preparation downloads the shared file. Pinning the
commit and checking SHA-256 adds an explicit update step when Setup changes.
The existing protected reader supplies access. Private AIOps retains the
frontend Basic authentication records. Separate AutoDeploy configuration
for TRA-dev selects only its required record.

Local checks passed for 10 TRA control cases, 10 Claude layout and result
cases and two private CaC checks. Controller simulations cannot establish
target permissions. Local control lint passed. The missing Zabbix collection,
library deprecation warning, initial SSH trust, actual target versions and
live deployment, repeat and recovery checks remain open. No live changes or
formal acceptance are claimed. Implementation 572b90a555863dd1fc6059a581661092eaf3ccc3 is verified on main.

## Align public Hub staging references — 2026-12-17 CET

Private AIOps 0.17.0 implementation `5372ec5` and documentation `b6f27b6`
move the existing fourteen Hub requirements and remote/repository sync
configuration from aap-content to usecase-infra. The first prerequisite project
sync can require these pins before application content is deployed. Versions,
providers, application behavior and protected profile values are unchanged.
This is a source ordering correction; no actual target Hub failure or successful
live synchronization is claimed by this documentation.

The primary agent authorized the matching public comment/documentation follow-up.
Public 2.9.3 corrects collections/requirements.yml to reference
usecase-infra/hub_requirements and updates README/TLDR/review evidence to the
published private baseline. Verification confirmed the parsed fourteen-entry
collection manifest is identical to 2.9.2 (source 91f2a0a); local documentation
link targets exist and whitespace validation passed. No runtime tests, new dependencies, AAP/model calls, private/NEXT writes
or trust changes are needed. Formal/runtime/tool/security and live acceptance
gaps remain open. Implementation `b2e47c94848e19f13df9a0b94a8bee09175a979a` was published through
SSH and fresh remote main readback matched the exact commit. No runtime tests
were added or repeated for the comment-only manifest correction.


## Link existing supporting-code reasons — 2026-12-17 CET

The primary agent authorized only the concrete missing rationale/comment-link
remediation from the AIOps source-review draft. Source 2.9.2 adds links at the
webhook implementation and its Ansible caller, and at existing command/raw task
sites. Existing suitable lifecycle links remain intact. README sections explain
the current capability choices; they do not select new modules, trust sources,
credentials, providers, models or lifecycle behavior.

This patch changes comments and documentation only. All fourteen changed YAML
files parse identically to source ccbcc56 (2.9.1), and webhook JavaScript is
identical with line comments removed. All 35 command/raw task sites have a
resolving local README rationale link; existing suitable links were retained. No new tests, dependencies,
AAP/model calls or private/NEXT changes are required. The review draft marks
only the scoped rationale-link finding fixed; formal acceptance, SSH trust,
EE/Hub/tool evidence, deprecations, XML dependency and live test gaps remain.
The patch increment follows the repository version rule. Implementation
`05bb2560f370d3af7e5e05ac28dd243e008faf6d` was published through SSH; fresh remote main
readback matched that exact commit. All 35 command/raw links resolve, the
fourteen changed YAML files parse identically to ccbcc56, and webhook executable
text is unchanged with line comments removed. Whitespace validation passed.
No runtime tests were added or repeated for comments.
The read-only trust assessment additionally traced owner-side/Base connection
bypass settings and the unverified Linux-MCP first-use scan. Public override
removal alone is insufficient. Existing known-host input patterns are not
approved pins. Authentication source and rotation decisions remain unresolved;
this documentation records the chain without selecting new trust controls.


## Publish source review evidence; acceptance remains open — 2026-12-17 CET

The source review used current full policy ee8db417 and the complete upstream
CoP guide fb5fcd6, checked against upstream. Its thirteen areas, directive-level
source dispositions, all supporting-code categories, certified/native alternatives,
actual local check outcomes and incomplete gates are recorded in
`docs/review-evidence-2026-12-17.md`. This is a draft evidence record, not a
Code_Review success report. A separate linked TLDR now supplies the required
quick overview. No Pages site or new pipeline/component was selected.

A reproduced process-exit guard defect was fixed by published implementation
`ebc18e7b86ba66ae0e46a42ba810fcac9eaf86ac` (2.9.1). Four focused Claude layout/
result methods passed, including five native failure-boundary cases; strict
production lint passed the changed runtime file. Fresh SSH remote readback
verified that exact commit on main. The new executable revision requires the
complete review/functional cycle before acceptance; source publication is not
live qualification.

The broader strict lint attempt cannot resolve locally absent community.zabbix
modules. APME/backends, selected immutable EE runtime, lxml/XML methods, security
control evidence and final full AAP functionality remain incomplete. The
existing infrastructure SSH trust override is an explicit unresolved security
disposition, not silently fixed or waived. Existing model/login/permissions,
protected identities, appliance administration, receipt/lifecycle and CloudCLI
holds remain. Numeric capacity evidence stays private. No live AIOps job,
installation, decryption or security-setting change was performed.


## Require successful Claude process completion — 2026-12-17 CET

Source review found that the analysis command deliberately retained nonzero
process results for reporting, but its final guard checked only JSON is_error
and Zabbix recovery. A safe native regression reproduced successful AAP-task
completion for process exits 1 and 124 with otherwise successful fields.
This was a confirmed local admission defect, not an observed live incident.

The primary agent authorized the bounded correction within the user's existing
review/rewrite request. Current official Claude Code headless documentation
states zero is success and nonzero indicates failure. Private source declares
CLI 2.1.331; the installed target binary remains unverified. Keep the existing
command, session, permissions, reporting and recovery flow. Add only a zero-exit
condition to the final assertion. No model/API operation or architecture change
is needed. Version advances from 2.9.0 to patch 2.9.1.

One native failure-boundary regression executes the actual parser and final
guard after a harmless local command replaces Claude. It covers successful
completion, nonzero failure, timeout status, JSON error and unrecovered trigger.
The four Claude layout/result methods pass in 6.129 seconds, including all five
boundary combinations. Focused strict lint is recorded with delivery evidence.
The new executable revision requires a restarted full review before acceptance;
missing APME, exact target runtime, XML dependency and final full AAP test remain
open. Implementation commit is recorded after it is known.


## Source publication verified; earlier block resolved — 2026-12-17 CET

This entry supersedes the publication block below. The primary agent inspected
only the two owned commits ahead of main and resubmitted the same SSH push with
the actual user rewrite request and standing instruction to publish each finished
commit. Automatic approval review allowed that request. No alternate command,
transport or approval bypass was used.

Fresh SSH remote readback verified main at
`3bcf4ad647ab23f45a59166dc17e13bad92d2ca6`, containing implementation
`49109f827562f391524bcda6f26a4a578800332a` and its source-check documentation.
The owning source worker independently fetched main and verified the same exact
remote tip before this documentation update. Both earlier local commits are
published; the earlier statement that they remain local is historical.

This records source delivery only. The focused check evidence and its limits
remain unchanged: four unchanged XML/provider test methods lack lxml, tool DSA
deprecation notices remain, and formal full review plus current-Base AIOps live
acceptance are unperformed. No AAP/VM/Hub operation or dependency installation
was performed for publication. The parent review task retains its unfinished
formal/deployed verification scope.


## Source publication blocked after local commit — 2026-12-17 CET

Implementation `49109f827562f391524bcda6f26a4a578800332a` contains public 2.9.0,
its README and native source tests. The SSH push to the intended owning main
branch did not execute: automatic approval review rejected direct default-branch
publication because it did not recognize sufficient explicit publication
approval for this rewrite. The primary agent was given the exact action and
reason. This is a publication control gap, not a failed live deployment.
No alternate actor, transport or indirect push is selected to bypass it.
The implementation remains local pending resolution of the native control.

Final focused verification passed 30 source cases (11 owning entry, four owner
reader, nine shared VM and six runtime control) and strict offline production
lint across 16 traversed files with no findings. The strengthened shared caller
includes real connection-alias setup, so its existence check distinguishes saved
Git guests from later in-memory hosts. Two updated lifecycle selection checks
passed; four unchanged XML/provider test methods remain unverified without
lxml, and fourteen other legacy lifecycle methods passed. Existing cryptography
DSA deprecation notices came from the tool environment. No AAP/VM/Hub operation,
dependency installation, formal acceptance or deployed result is claimed.


## Adapt current Base deployment interfaces — 2026-12-17 CET

The user requested AIOps review and necessary rewrite. The source assessment
published as `61c2647` identified four concrete integration gaps. The approved
focused adaptation reuses the native target-local prerequisite and shared Base
VM jobs; it preserves application code, later runtime TRA creation, model/auth
settings, owning CCNG delivery, vendor appliance behavior and existing holds.
Exact decision time is unavailable.

The user confirmed one AAP per use case for now and directed retention of saved
MAC/IP/hostname values. Base's optional `define_vm_mac` provides that interface;
AIOps passes the saved MAC unchanged and checks imported guest identity before
creation. Future central identity management is deferred. This supersedes the
earlier unresolved MAC question below; no protected values are changed here.

The primary agent approved reusing existing Base Git/Vault/API credentials and
two job-local private checkouts. A small owning native argv entry is necessary:
static import_playbook parses before downloaded input exists and cannot be
wrapped in always cleanup across whole-play failures. Native builtins suffice;
no general helper, new credential source or duplicated application plays were
introduced. Private files and the SSH key remain inside the invocation's private
scratch roots, with mode 0600 and always cleanup; hard termination is not covered.

The primary agent approved using that same prerequisite with only the existing
aiops_tra_prepare tag for the later runtime TRA job. The full path excludes TRA;
the narrow path selects only TRA, then existing CA/hosts preparation. Separate
Claude/MCP and CCNG jobs remain later runtime steps. Authentication-only selection
never provisions. Always-tagged target/input checks run for admitted tags.

Existing receipt support is opt-in and absent from active private declarations.
The new shared-job boundary cannot establish exact prior creation provenance;
it refuses receipt-aware deployment before mutation. Historical owning receipt
and reversal helpers remain, without manufactured provenance or a new removal
acceptance claim. Existing retirement and CloudCLI holds remain.

Public source advances from 2.8.0 to 2.9.0, paired with private 0.16.0 and Base
1.14.0's optional saved-MAC form. Focused native fixtures exercise actual template
rendering/guards and local child execution using synthetic archives/Controller
responses. Strict offline checks use existing dependencies only. The 11 entry, four owner-reader, nine shared-VM and six runtime source cases
passed, as did strict offline production lint across 16 traversed files.
Two obsolete lifecycle source assertions were updated and passed. Four unchanged
XML/provider helper methods remain unverified: every available local interpreter
checked lacks lxml; a targeted existing-tool rerun confirmed that dependency gap.
Fourteen other lifecycle methods passed. No dependency was installed.
The implementation commit is recorded after publication. No AAP,
guest, Hub or protected live input operation was performed. Formal full CoP/APME
and deployed functional acceptance remain unperformed for this adaptation.


## Assess current Base integration — 2026-12-17 CET

The user requested AIOps review and a rewrite where necessary. Source review at
public `746dcc8` (2.8.0), paired with private `6800bef` (0.15.1), found four
current Base integration gaps: absent prerequisite CaC stage, obsolete shared
VM/template interfaces, retired owner input paths, and reliance on the former
caller's role/file context. Both published references were verified through
fresh SSH remote reads; the older primary checkouts were preserved. Exact review
time is not recorded here.

Agent assessment: a targeted orchestration/CaC adaptation is necessary; the
findings do not justify rewriting the demo applications. Native Base jobs and
the existing target-local prerequisite mechanism are the proposed reuse path.
This is a source assessment, not formal CoP/APME review or deployed acceptance.
No AAP/VM operations, credentials or protected profiles were read or changed.

The private VM declarations retain explicit MACs and addresses, while Base
Define derives MACs. Protected values must not be changed merely to fit the new
interface. Input delivery and any actual mismatch require direction before the
dependent implementation. Preserve the existing runtime TRA/application boundary,
retirement/provenance restrictions, CloudCLI retirement conditions, native model,
authentication and permission settings. The proposed delivery mechanism remains
under discussion; no replacement credential source or new framework is selected.

## 2026-12-13 (CET) — Keep transferred TODOs high level

The user required only high-level TODO summaries. Keep each transferred item's
goal, essential constraint and finish check; leave unrelated sections unchanged.
This documentation-only correction preserves deferred scope, private/Vault
boundaries and the existing version.

Documentation `88c7d44ee6228af12a0bb1ff56c6dac6a85f296b` was published to `main`;
fresh SSH remote read-back verified the exact tip at 2026-12-13 14:43:32 CET.

## 2026-12-13 (CET) — Retain deferred frontend work in the project TODO

The user requested importance/necessity assessment of unfinished Beads records
and transfer of deferred work to owning project TODOs before closing the old
records. Exact message times are unavailable. Keep frontend per-user management
(`bead-wd-dv2`, agent estimate 8/10), named-AAP frontend-retirement integration
(`bead-wd-r1wn`, 8/10), and optional presenter extras
(`bead-wd-0gnz.45.15.4`, 3/10) in the existing TODO with their constraints and
verification gaps. Existing full-file authentication and current reversal hooks
do not establish the distinct future capabilities.

The older documentation-only requirement/notification outcome (`bead-wd-1xi`)
is supported by the published frontend-user-management requirement; it does not
mean that per-user automation was implemented. Verify documentation publication
before transfer closure. Keep protected identifiers/configuration in the private
companion and credentials encrypted. Active work and unanswered inputs remain
in Beads. No application/version, target, authentication or lifecycle change
is made, and no deployment or removal is run by this documentation update.

Documentation implementation `7106159ade9e38d2fd5543114f75fb72eb7c66a5` was
published to `main` and independently verified through fresh SSH remote read-back,
recorded 2026-12-13 14:38:59 CET. Only the repository documentation was delivered;
the deferred frontend capabilities and their live acceptance remain future work.

## Publish lifecycle source 2.8.0 — 2026-12-13 13:04:58 CET

Implementation commit `24516b23f40b1f3cafadb44a4b550bd956122a35` contains the approved deployment-only receipt,
provider/reference evidence and owning reversal source, tests and version/docs.
SSH push was followed by a fresh remote main lookup matching that exact commit.
This supersedes earlier pending publication status, without claiming live
combined deployment/removal, broader unchanged-suite coverage or formal review
acceptance. Current safety holds and scoped test evidence remain documented.


## Prepare lifecycle source 2.8.0 for delivery — 2026-12-13 CET

The approved feature keeps authoritative VERSION at 2.8.0 for the combined
owning receipt/reversal and provider-reference delivery. The README distinguishes
prepared source from deployed acceptance and supplies the existing repeatable
fixture command, generic VM/registry ownership and helper capability gaps.
Historical versions and verification records remain unchanged.

Deployment-created VMs are volatile whole retirement units, including later
workload data and snapshots. Preexisting guests, separate runtime-created VMs,
the ordinary runtime TRA and shared base/backing images remain protected.
Current AutoDeploy intentionally holds removal before quiesce when retained VM
references coexist with external effects/hooks; this first draft supplies no
automatic sharing-aware external cleanup or new external-resource registry.

The final scoped native/model evidence is recorded below. Initial broad suite
and lint checks are identified separately from later targeted provider/domain
checks; live functional acceptance, recreation and formal review remain
unperformed. The initial nginx baseline guard has no runtime fixture. The
coordinating owner will record the implementation commit ID and verified
publication after delivery; no ID or publication evidence is fabricated here.
No live resource, credential source or agent rule was changed by preparation.

## Shared VM reference identities — 2026-12-13 CET

Approved compatibility correction before code: require a full canonical,
nonzero domain UUID at native capture, matching the global model. Missing,
malformed or nil identity must stop before publishing a usable receipt.

Final native guard/model composition passed three methods in 37.637 seconds.
The actual shared VM model accepted three valid created/owned/unowned outputs
and rejected three contradictory provider/domain/name proofs. Nil and malformed
domain IDs failed before publishing a usable receipt. Results recorded
2026-12-13 12:53 CET; no live deployment/removal or formal review ran.

Integration correction approved before code: reference creation flags represent
provenance, not whether creation happened in this invocation. An owned rerun
keeps true only with exact prior provider/domain/name creation proof; genuinely
unowned reuse remains false. This aligns cumulative creation proofs with the
shared registry model without creating new ownership.

The correction defaults missing creation indicators to false. Only the actual
successful RHEL/appliance creation branches explicitly assert new creation;
exact prior proof supplies owned-rerun provenance. Three affected native methods
passed in 43.268 seconds, including absent flags, genuinely unowned reuse and
provider/domain/name mismatches. The initial proposed patch retained an unsafe
true default and automatic approval review rejected it before code changed;
the accepted fail-closed correction replaces that proposal. No live action ran.

Recorded before producer code changes. The user approved shared VM consumers
across AAP instances, keyed by actual libvirt provider host UUID plus domain
UUID. The owning producer must capture selected infrastructure references for
both created and reused guests, independently from deletion provenance in
`created_vms`. Do not infer identity from host aliases/IPs, copy credentials, or
include the ordinary runtime-created TRA. Preserve original protected baselines,
partial receipts and completion guards. Unknown preexisting appliance mutation
remains refused. This addition changes no live authorization; implementation,
registry integration and deployed acceptance remain pending. The coordinator
records the eventual implementation/publication commit.

Source implementation emits actual provider identity and full created/reused VM
references, preserving previous references and partial evidence. Completion
requires reference membership for every retained creation proof. Missing or
different provider provenance blocks reuse; it never becomes a new creation
claim. Native XML parses the existing virsh capabilities read because selected
virt modules expose no host-UUID query. Provider URI remains qemu:///system,
matching their existing default. Four affected methods passed in 19.638 seconds,
then two final membership/completion methods passed in 6.625 seconds. The final
two created/reused capture methods passed in 11.252 seconds after preserving
prior metadata and DNS/external baselines in partial records. Actual NIC source
and MAC fields are parsed natively. Both changed owning entrypoints passed
native syntax checks; affected YAML duplicate-key parsing, Python syntax and
whitespace checks passed. Recorded 2026-12-13 12:39 CET; exact earlier test start
times are unavailable. No new dependency,
credential source, live action, commit or publication was performed here.


## Deployment-created VMs include volatile workload contents — 2026-12-13 12:15:55 CET

The user explicitly selected retirement of deployment-created VMs as complete
units: “yes, retire them altogether. Workload data is volatile.” This includes
later in-guest application data and snapshots belonging to those VMs. It resolves
the earlier ambiguity about preserving all later workload effects. The exact
user-message time is unavailable; this is the decision recording time.

Pre-existing/reused VMs and separate resources created later by workload jobs
remain outside this removal scope. For example, AutoDeploy-created AAP instances
and an AIOps runtime-created TRA remain preserved. A reused Satellite is not
adopted as deployment-created. VM UUID/provenance checks, shared backing-image
protection and bounded disk/snapshot artifact selection remain mandatory; this
decision grants no blanket deletion by name or label and starts no live cleanup.

Alternative considered: block retirement after later workload state/snapshots.
The user rejected that retention requirement for these volatile owned VM units.
Implementation and source tests must cover the selected whole-VM boundary; live
acceptance and publication remain separately evidenced.

## 2026-12-13 11:36 CET — Own deployment-only infrastructure reversals

Recorded before code changes. The user approved implementing the first lifecycle
draft with a protected record per AAP instance, explicit owning reversal
playbooks, shared-consumer preservation and CoP where supported. The exact user
message time is unavailable; this is the documentation record time. AutoDeploy
owns combined orchestration and generic VM retirement; AIOps owns its deployed
DNS, web-edge and selected guest configuration reversals. Shared-object
versioning and EE-version consumer mappings remain later work.

The source implementation will emit only actually deployment-created VM
identities and complete before/applied evidence for external changes, retain the
earliest applicable baseline on repeats, and preserve the runtime-created TRA,
preexisting guests, shared ACME/base configuration and unrelated resources.
Unknown ownership, unavailable prior values or later conflicting edits must
stop the affected change. Do not equate current catalog membership with creation
provenance or mark a partial receipt complete. No new framework, service,
credential source or live operation is selected by this implementation.

Root delivery owns versioning and publication. Implementation and fixture
results, their limits and the resulting commit ID remain pending.

### Owning source implementation and fixtures — 2026-12-13 12:03 CET

Source now produces protected actual-effect receipts and explicit preflight,
before-retirement, after-retirement and verification hooks. The caller pins the
resolved source commit; the receipt records the wrapper digests. Native file,
metadata, selected hosts-entry, DNS and named certificate guards preserve later
changes, runtime-created siblings and shared base/cache/ACME material. Existing
unknown appliance administration blocks before mutation. The runtime-created TRA
is excluded from VM receipts and only actually selected preparation fields enter
its external-effect receipt. No new catalog flag or provisioner is introduced.

- Native fixture development found and fixed an empty hosts-line selection and
  a mutually exclusive XML-module argument pair. A local old collection copy was
  rejected as the acceptance baseline; the installed pinned 13.5.0 copy was reused
  without installation. Exact VM XML capture and aggregate receipt fixtures passed.
- The first broad run passed 30 of 31 methods; an unchanged website fixture failed
  because the isolated read-only container lacked its remote temporary-directory
  setting. Correcting only that invocation fixed the fixture. The consolidated
  source suite then passed all 32 methods in 115.894 seconds.
- Official Certbot deletion guidance prompted the final guard against later nginx
  certificate consumers. Its native boundary fixture passed in 5.350 seconds.
  All tests used owned temporary files and loopback fixtures, never live services.
- Five source playbooks passed syntax checks before the final two nginx read guards;
  final YAML parsing passed afterward. The prior-state nginx guard is not runtime
  fixture-covered. Live nginx/certbot/DNS/retirement/AAP acceptance, strict lint and
  formal review remain unperformed. Root review/versioning/publication and the
  implementation commit reference remain pending.

Elapsed implementation/fixture time from the 11:36 CET documentation checkpoint
to this 12:03 CET record is about 27 minutes. Native fixture execution, correcting
the proven capture/module issues and resolving the container's temporary-path and
collection selection accounted for the main delay; active effort and waiting were
not measured separately. No durations from overlapping checks are summed.

## Project label coverage (2.7.1) — 2026-12-13 10:38:28 CET

User decision: use `aiops_selfhealing` as the canonical project label on supported
AAP job templates, workflow templates, inventories and schedules, superseding old
project labels. The active template definitions already use the selected name.
Add the same explicit desired association to the 2 owned
inventories; keep runtime variables, SCM behavior, resource state and workload code unchanged.
The inventory-module capability gap is handled by the coordinated AutoDeploy
post-apply association step, not an unsupported module argument or a new helper
in this project. The explicit `labels` metadata is ignored by the existing CoP
inventory role until that step consumes it. No schedule is created or enabled.

Public 2.7.1 and private 0.15.1 form this metadata/documentation
patch. Source checks and exact-label/data-preservation comparisons are recorded
at handoff; live apply/readback is separate and is not claimed by this entry.
The existing absent-resource markers and historical archives remain unchanged.
The exact-label source check passed for eleven active job templates, one
workflow and two inventories. All non-label inventory data matched the previous
revision; the absent Destroy VMs marker remained unchanged. The private CaC
TRA/workflow regression suite passed both tests. Whitespace validation passed.
These are source checks, not a deployed label readback or software functional test.

Label CaC implementation: `6cf57860b0132074998c37c1d1db937152be0c00`.


## 2026-12-12 19:42:24 CET — Keep the deferred frontend-retirement item in the owning TODO

The user asked whether deferred work is documented in its repository and asked
about recording the missing items in TODOs. Add the already deferred named-AAP
frontend cleanup integration to the existing TODO, linking current README limits.
The Disable job's webhook-include cleanup is not a full frontend retirement hook.
Ownership, exact cleanup scope and preservation boundaries remain undecided;
this note starts no implementation, cleanup or live test. Beads retains live
status/ownership. README already links TODO; code, version and protected inputs
are unchanged. TODO implementation: `3b04c42`.


## 2026-12-12 17:50:06 CET documentation — Read shared settings from the standard AutoDeploy inventory

Implementation commit for the source changes in this entry: `da9e12f03c0aed899a9d07d84566bac622242de6`.

The approved Git-sourced inventory rollout moves AutoDeploy runtime settings
from the manually applied CoP inventory object into
`usecases/autodeploy/inventory/hosts.yml`, under `all.vars`. AIOps's infrastructure
and legacy appliance consumers use that owning file directly; the matching
private pointer changes with them and the obsolete inventory-name selector is
removed. Keeping the old shape would either break these consumers or duplicate
the shared settings. Native `include_vars` and lazy template evaluation remain;
no new helper, plugin, secret source, runtime policy or inventory sync is added.

This coordinated source change is public 2.7.0 / private 0.15.0. The existing
AIOps Git inventory and fast, unsynchronized website inventory are preserved.
Three focused native-Ansible regressions passed on existing core 2.20.10 /
Python 3.12.15, including both actual reader tasks, unused unresolved templates
and missing-input refusal. A protected real prior/migrated owner-file comparison
also preserved all fifteen selected values; the only reported change was an
in-memory `add_host`, with no connection. Full-playbook syntax checks passed after
mounting the existing installed collections read-only. Initial syntax checks
without that mount could not resolve community.libvirt. Strict lint remains
unperformed because the selected image has no ansible-lint; no tool was installed.
These checks do not prove AAP/guest deployment. Source publication, live apply
and end-to-end acceptance are not established by this draft. Implementation commit reference will be added
after the coordinated implementation commit exists.

## Verify existing-appliance administration and generic shutdown — 2026-12-11 19:01:57 CET

Completed the user's previously approved selected test-appliance acceptance.
The same normal infrastructure entrypoint applied the published source without
changing appliance account/key/sudo/root-hash state on repeat. Independent
strict SSH checks accepted the existing vaulted new root password, rejected
the exact vendor password and confirmed the existing shared key could obtain
sudo UID 0. Passwords stayed in protected input files/stdin, never command-line
arguments or published output; owned temporary material was removed.

The normal generic shutdown job selected only that appliance and succeeded
through its Python-free guest command. ACPI and forced power-off were skipped.
The existing operational route restored the initial running state; the normal
HTTPS application API answered afterward. All observed guest identities/power
states and selected persistent XML/network configuration matched the baseline.
No new key/password/source or SSH host-check exception was introduced. The
source was unchanged from implementation `0c73b15`; this is documentation-only
acceptance evidence for its published descendant, not a new implementation,
fresh provisioning, retirement or universal lifecycle acceptance. Exact job
receipts and tested private revisions remain in the private companion.

## 2026-12-11 CET — Recover current AIOps knowledge from owning repositories

The user selected repository documentation, IaC and established protected
inputs as the continuation baseline on 2026-12-08, then explicitly requested
missing knowledge and decisions be published on 2026-12-11. Chat backups and
shared Dolt are not the baseline. This does not delete existing records, remove
Beads as the live tracker or establish successful repository-only recreation.
Exact decision times are recorded only where known; this is the recording date.

Reconcile README/TODO with published public 2.6.0 (`2f3a22b7bbb9453b021950c7b014625746b53018`)
and private 0.14.0 (`73ca0477a0126287af4590ce8859d1efa59d4880`): the TRA control
path is source-delivered, with live module/API/RBAC and functional acceptance
still separate. Earlier target tests cannot verify the newer orchestration.
The private companion records protected targets, terminal results and acceptance
qualifications; public text carries the generic operating contract only.

Recovered supersession: the user withdrew hypervisor split DNS on
**2026-12-04 18:43 CET**. This supersedes the earlier Infrastructure bullet and
old TODO prescribing a later switch to names. Keep address-based proxy upstreams;
expiring guest DNS names had caused nginx configuration validation failures.
The existing TRA-local AAP CA/name mapping is a different prerequisite and
remains. Upstream implementation and rationale:
[AutoDeploy reversal 39eb5cd](https://github.com/kvegh/aap-autodeploy-configascode/commit/39eb5cd11914a036c793b0436c603c16221f0cf7),
[reservation follow-up 52969e4](https://github.com/kvegh/aap-autodeploy-configascode/commit/52969e4f0edb7ab3dbfe7ca8304423cc5de5205a).
No DNS or host configuration is changed by this correction.

The old request to pin a certified Podman collection was already resolved by
community `containers.podman` 1.21.2 (`bbca191`; first-deploy entry below).
Keep the current pin and content assessment; this review makes no new product
certification claim. The recovered user message requests per-user frontend
management on **2026-11-05 11:15:06 CET**.
Retain that future management requirement,
formal review, repeat-run review and presenter extras as unimplemented/deferred
intent. Current full-file Basic-auth management is not proof of per-user changes.
Historical 1.x CloudCLI, writer/import-only and teardown proposals must be
reconciled before reuse; they do not override the lean rewrite or generic VM
ownership.

The 2026-12-10 TRA ownership/key-source decision keeps development inputs in
private AutoDeploy and automation inputs in private AIOps, with separate stable
Git identities encrypted once in AutoDeploy and referenced on rebuild. Setup
supplies reusable bootstrap; CCNG owns its installer/provider login inputs.
Sources: [Setup contract at 05a15d5](https://github.com/kvegh/Setup-Agentic-Dev-Environment/blob/05a15d5ba0d0ce9d94c026c9d40d5dc0deba5ab3/README.md#guest-bootstrap),
[AIOps entrypoint c42019c](https://github.com/kvegh/aiops-selfhealing-demo/commit/c42019c9c6b41e348a0293ef319017b6cb8cd3f3).
Derived continuation rule: shared tool capabilities do not imply shared targets,
provider selection or credentials. No bootstrap integration, credential source,
architecture or live operation is added here. Documentation only; versions stay
2.6.0/0.14.0. The documentation commit is identifiable in Git history; executable
implementation references above already exist. Initial knowledge publication:
`bc03f82e2ccc2f95d3a6d32942ba0b234400d8c7`; website-jail follow-up:
`8fb05d60051ac264a7b2661963616b1b12a966a0`.


## 2026-12-11 CET — Recover website fail2ban ownership and qualify the gap

At **2026-11-19 05:32:49 CET**, the user assigned nginx fail2ban rule setup
to AIOps and kept package installation in base. At 05:33:59 CET the user
confirmed that base keeps the SSH jail. Current
[AutoDeploy ownership documentation](https://github.com/kvegh/aap-autodeploy-configascode/blob/880cbfe144845e6670ad5837a098904d8ff6ed85/README.md)
still places use-case nginx jails with their website owner. This missing
cross-repository decision belongs in AIOps knowledge too. Its later
2026-12-07 approximately 12:55 CET refinement limits nginx bans to HTTP/HTTPS;
the SSH jail retains its own port. Do not inherit an all-ports default.

Qualification from the 2026-12-03 rewrite analysis: old fail2ban stop/reload
logic was a host-specific audience-NAT workaround, rated unnecessary for the
lean demo, and not carried forward. Current AIOps source has neither those
toggles nor nginx-jail declarations. The surviving upstream ownership contract
therefore does not prove implementation here. Record the coverage gap for
reconciliation with the current approved demo goal; do not silently reinstate
the old logic or select a new protection architecture. No package, jail,
firewall, service or runtime setting was changed. Documentation follows
`bc03f82e2ccc2f95d3a6d32942ba0b234400d8c7`; versions remain unchanged.


## Narrow fresh-TRA AAP preparation (2.5.1) — 2026-12-09 CET

A read-only diagnostic on the freshly provisioned test TRA at 23:25:08 CET
confirmed both concrete prerequisites were missing: the configured CA file was
absent, and the AAP public name resolved to an address refusing MCP port 8448.
The user had approved replacing this selected test guest and rebuilding with
current CCNG main. Reuse the existing infrastructure preparation instead of
adding an ad hoc configuration path, another wrapper or a new job template.

Add `aiops_tra_prepare` to the existing target-preparation play, TRA CA/AAP
mapping play and temporary-key cleanup task. Keep the existing frontend-auth
filter and full-run behavior. The final play's other public checks are not
selected by the new tag. Existing protected inputs and connection/TLS policies
are unchanged; no provision, Zabbix, DNS, vhost or other-guest mutation belongs
to this filtered run.

Offline core 2.20.10 native tag evaluation selected exactly 15 builtin tasks
across the three intended plays: target preparation, the TRA CA/name mapping,
and cleanup. No Zabbix, DNS, frontend, VM creation or other-guest task was
selected; the frontend-auth filter and full-run task selection were preserved.
Selected-task syntax passed with only an expected absent synthetic TRA inventory
warning. The first temporary check needed native Play/Block parents for its
Task evaluator; correcting that test setup required no production change.
No dependencies were installed. Full-playbook syntax retains the previously
reported local collection gap. Live apply/DNS/TLS verification remains separate.
Implementation commit: `aa4223ad961a4002da90cd9b07cbd8847a255b42`.


## Fresh test TRA compatibility with CCNG 2.x — 2026-12-09 23:14 CET

The user explicitly approved destroying the selected test TRA and rebuilding
it with current CCNG main. Production and the local development installation
remain outside this action. The prior 1.53 rollout is historical acceptance,
not proof that a fresh 2.x installation works.

Align the existing AIOps account with CCNG's managed layout: one Claude profile
under `ccng-wd/claude`, one project under `ccng-wd/projects`, and the same
`CLAUDE_CONFIG_DIR` for settings installation, MCP preflight and EDA-launched
Claude. Preserve the existing provider, model, login inputs and MCP permissions;
no provider or credential architecture is introduced. Existing profiles and
sessions are not migrated. The owning CCNG configuration repository already
declares main for both project and deployment revision; the selected target's
stale beta binding needs that existing configuration applied, not another
competing declaration in AIOps.

Public 2.5.0 and private 0.13.0 implement this alignment. Three focused
regressions passed in the existing offline core 2.20.10 execution environment
(0.045 seconds). Actual private inputs rendered the three approved paths, and
syntax validation of the four changed builtin tasks passed. The first test
attempt needed test-only recursive trust tagging for core 2.20; the repair did
not change production behavior. Full-playbook syntax validation was blocked
by an already-required collection absent from this local image; no dependencies
were installed. Live login, MCP and recovery acceptance remain unverified.
Implementation commit: `73990eb2fafe3d755fdc928c6c416cd128a23e09`. Publication and live
acceptance are separate steps; this entry records local source verification.



## Limit frontend authentication updates (2.4.1) — 2026-12-09 19:59 CET

The user-authorized frontend login correction requires applying its protected
private CaC without selecting unrelated infrastructure or appliance
administration. Add the standard `aiops_frontend_auth` tag only to target
preparation, the existing protected Basic-auth copy task and temporary SSH-key
cleanup. The paired deployer correction forwards an optional tag selection; an
unfiltered run keeps the full infrastructure behavior. No helper, component,
credential source or service restart is added.

The password file is read per request, so this correction needs no nginx reload.
VM, DNS, certificate and appliance tasks remain untagged; imported appliance
plays gather no facts and contain no explicit `always` tags. Offline
`--list-tasks` with the existing core 2.20.10 execution environment and cached
`community.libvirt` 2.4.0 selected exactly 13 preparation/auth/cleanup tasks;
every unrelated play selected no tasks. Default `--tags all` retained the
normal infrastructure tasks. The YAML data comparison confirmed only the three
tag additions. No credentials were mounted and no task or network operation
was executed. Live authentication validation is pending. Implementation:
`fce0bce03018408eba8fc867e2e8364fae1253d6`.

## Publish permanent appliance administration — 2026-12-09 19:30 CET

The user explicitly approved publication of the prepared AutoDeploy/AIOps
public/private repositories before testing. The normal SSH push published
2.4.0 at `eb4087a`; independent remote-reference readback matched. This includes
implementation `0c73b15` and preserves concurrent frontend documentation through
`a69d69f`. Eight focused target-core bootstrap checks and standalone playbook
syntax validation passed. Appliance account/key/sudo/password deployment remains
live-unverified. The existing infrastructure job also reconciles other AIOps
components, so its live-test scope requires a separate decision.

## Permanent shared appliance administration (2.4.0) — 2026-12-09 CET

User decisions: configure the existing shared AutoDeploy automation account and
current SSH key automatically after Zabbix appliance VM deployment, keeping the
setup simple. Replace the documented vendor root default with a generated safe
password of exactly 78 characters, encrypted in the private AIOps repository.
The user explicitly answered yes to the exact `NOPASSWD: ALL` approval request;
this resolves the earlier native-review rejection for that privilege. Native
SSH host-key policy is not overridden. No new key pair or package installation
is approved or introduced.

Implementation: dedicated SSH alias, protected vendor-root bootstrap when the
shared login is unavailable, one account/key/sudo reconciliation on every run,
verified shared-key/sudo access, then stable root hash rotation. Existing API
connection variables remain separate. Agent choice:
use small raw tasks with existing OS utilities because the probed vendor image
has Python 3.6.8 and the selected core 2.20 requires target Python 3.9 or later;
normal account/file modules cannot run. Adding another interpreter or execution
environment was not selected. No persistent helper or new credential store is
needed. Subsequent replacement of the management key needs its own recovery
procedure; automatic rekey recovery is outside this change.

The public/private website work published during this session was preserved by
merges `237744e` and private `471efc6`. Existing generic VM changes remain intact.
Eight offline regressions passed in the existing Ansible 2.20.10 EE, including
real templating/shell syntax, multi-key quoting, hash update/no-op behavior,
both authentication paths and successful-login reconciliation. The final
playbook syntax check also passed with the existing libvirt 2.4.0 collection;
its synthetic inventory produced a same-name host/group warning. No dependency
was installed. Implementation commit: `0c73b1596a8b4d8b0f20fe4b6dad2cba77f59fd9`;
live deployment and guest shutdown remain unverified for this change.

## Shutdown and destroy by AutoDeploy's generic job templates (2.3.0) — 2026-12-09 08:40 CET

User decisions (Karoly Vegh, 2026-12-08 and 2026-12-09 CET, in chat; recorded
in Beads bead-wd-4gak): deploy stays per OS ("AutoDeploy - Deploy RHEL VMs",
"AutoDeploy - Deploy Windows VMs"); ONE generic OS-independent "AutoDeploy -
Shutdown VMs" (guest shutdown via SSH or WinRM, wait at most 1 min, ACPI, wait
at most 1 min, power off; login failures do not stop the escalation) and ONE
generic "AutoDeploy - Retire VMs" (RHEL: rhc unregister if reachable; then
power off at once and remove disk(s), Windows NVRAM and stage snapshot files
`<name>-*`, DHCP entry, AAP inventory hosts and DNS records if any); retire
never touches the Git CaC (the architecture defines the VMs; retire is for
redeploy); they replace the projects' own shutdown/destroy jobs, removed in
the same release; the job templates come from AutoDeploy's base content.

Change: `playbooks/destroy.yml` removed; "AutoDeploy - Retire VMs" and
"AutoDeploy - Shutdown VMs" with use case "AIOps self-healing" replace "AIOps -
Destroy VMs" (retire also removes the DHCP entries and AAP inventory hosts;
the deployer recreates them). Comments in `aap-infra.yml` and
`deploy-zabbix-appliance.yml` and the README updated. The Zabbix appliance is
kind `linux` (no Red Hat registration; agent choice). TRA-dev stays outside:
the lists are the private `aiops_infra_rhel_vms` and `zabbix_appliance_vm`.

## 2026-12-08 18:09:40 CET — Bind the demo VM identity through the shared provisioner (2.2.0)

- User decisions: AIOps deploys its own versioned demo automation VM through
  AutoDeployer's generic VM capability, then installs Claude/MCP and CCNG on that
  target. Development remains separate. Exact message times are unavailable.
- Reuse the generic UseCase infra job supplied by base AAP configuration and
  the existing shared role; no additional VM job, wrapper or provisioner is
  introduced. The shared-role migration is `d20894587bd1440cf8df32ec47f919b24d42bc1b`;
  AutoDeployer's role implementation is `fae546a5d8665439cb1374189746fb6a248f3a8c`.
- Keep logical application target `tra` while private configuration selects the
  actual versioned VM. An optional inventory alias adds the actual in-memory
  host to the logical group; newly created guests retain the role's own setup
  group. AAP inventory connection and teardown resolve the protected target
  name rendered at CaC apply; application jobs need no extra API credential.
- Verify the resolved guest's hostname before changing its application setup.
  Proxy routing, sizing and real browser origins stay in private companions.
- This supersedes the earlier pending-integration description. Existing guests
  and legacy access remain intact. Deployment, rerun and full functional
  acceptance are still unperformed; CloudCLI retirement remains gated.
- Implementation commit: `13ec2f518b370953ce5f43e5a3b904135ea85045`.

## RHEL VMs by the shared AutoDeploy role rhel_vm, Zabbix appliance in its own playbook (2.1.0) — 2026-12-08 13:50 CET

User decisions (2026-12-08 CET, in chat; recorded in the AutoDeploy history entries "Shared VM roles: detailed decisions" and "Shared RHEL and Windows VM roles implemented", private AutoDeploy "Address plan per project"), implemented by an agent, committed locally, not pushed, not run:
- `playbooks/aap-infra.yml`: the VM creation of tra and testserver1 (DHCP reservation, image copy, resize, virt-customize, virt-install) and the "Prepare the RHEL VMs" play (wait, rhc, growpart, filesystem) are replaced by the AutoDeploy role `rhel_vm` (play on the hypervisor) and its `setup` entry point (play on `rhel_vm_created`); the replaced code is deleted. Setup now runs only for VMs created in the same run (before: registration and growth on every run). New: the RHEL guests are fully updated at creation, reboot if needed.
- Zabbix appliance (not RHEL): moved unchanged in behaviour to `playbooks/deploy-zabbix-appliance.yml`, imported by `aap-infra.yml` between RHEL creation and setup (reservation, download, unpack, copy when undefined, virt-install, frontend wait).
- Disk files `<VM name>.qcow2` (were `aiops-<VM name>.qcow2`). `destroy.yml` needs no code change: `virsh undefine --remove-all-storage` finds the disk through the VM definition; its comment names both patterns.
- Addresses (private 0.9.0): AIOps range .60-.69; the configuration and the README follow, no address is hard-coded in this repository (inventory, Zabbix agent and Zabbix host interface use DNS names).
- The role comes from the AutoDeploy checkout through `ANSIBLE_ROLES_PATH` (set by the deployer; a manual run needs it).
Agent choices:
- Order: Zabbix appliance between RHEL creation and RHEL setup, so the new RHEL VMs boot while the appliance is created.
- Address order kept as before: zabbix .60, tra .61, testserver1 .62 (private configuration).
- RHEL VM entries carry no `image`: the role default (RHEL 9.9 KVM image) applies, as the standing principle of 2026-12-08 says; no `aiops_infra_rhel_root` (the role reads the root device from the mount facts).
- The Zabbix playbook keeps its `virsh list` command (behaviour unchanged) instead of `community.libvirt.virt list_vms`.
Verification: YAML load of the changed configuration; `ansible-playbook --syntax-check` of `aap-infra.yml`, `deploy-zabbix-appliance.yml`, `destroy.yml` in `localhost/ee-proj-aap-cac:2.0.0` with the AutoDeploy roles path and community.libvirt 2.4.0; rendering of the proxy upstreams with the private configuration; grep: no old address or `aiops-` disk name left. Only the full hardware-reset test can show: the role's run against the hypervisor, the update and reboot of the new guests, the Zabbix import order, DNS answers for the new addresses.
Version 2.1.0. Implementation commit: this commit.

## 2026-12-08 — AutoDeployer owns generic guest provisioning

Recorded 2026-12-08 09:24:03 CET; the exact user-message time is unavailable. The user
explicitly approved this ownership boundary in the current discussion.

- Decision: the CCNG deployer installs the application into an existing VM and
  never provisions its own VM. Both demo automation and development guests use
  a generic VM-deployment capability owned by AutoDeploy.
- Base configuration provides and registers the callable AAP provisioning job;
  it does not automatically create the demo or development guests. Callers
  request provisioning separately, before guest setup and application install.
- Responsibility: AutoDeploy owns VM provisioning, existing setup/project
  repositories own application-specific and development setup, and CCNG owns application
  installation. The demo deployment will consume the generic provisioning
  capability before guest setup and application installation. Its current
  project-owned guest creation has not yet been replaced by that integration.
- Reason and tradeoff: one generic provisioning capability serves both guest
  roles without duplicating VM lifecycle logic in the application installer;
  callers must arrange the VM prerequisite before deploying the application.
  This supersedes any interpretation that CCNG should create its own VM.
- Preserved decisions: separate local agent backends, private browser origins
  and approved resource choices in protected inputs. CloudCLI remains until
  clean CCNG redeployment on a new demo VM and successful AIOps demo
  functionality testing with it; existing code/runtime stay until both hold.
  No endpoint, host value, credential or permission is changed.
- Status: approved requirements only. Generic-job registration and integration,
  implementation testing and deployment remain pending. No runtime
  implementation commit exists for this decision; no code or runtime change is
  implied by this documentation record.

## Old code archive removed (2.0.10) — 2026-12-08 06:24 CET

User decision (2026-12-08 CET, in chat): `git rm` the `archive/` folder (1.8.1 code,
155 files); it stays in the Git history (last present in `d50add1`). This follows
the 2026-12-04 decision to drop archives once the rewrite is feature complete
(full rebuild test passed 2026-12-05). README and TODO now name that commit.

## AutoDeploy references follow the rename (no NGNG names) — 2026-12-08 05:31 CET

- Follows the user-approved AutoDeploy rename: the vault key `vaulted_controller_credentials_hactar_ng_ansible_ngng_ssh_key_data` is now `vaulted_controller_credentials_hypervisor_ssh_key_data` (`playbooks/aap-infra.yml`, `playbooks/zabbix-legacy.yml`); the inventory path and name `AutoDeploy` change in the private repository (0.7.1, `653e604`). Reference rename only, no behaviour change.
- User decision (2026-12-07 evening CET, approved in chat): the AutoDeploy objects lose their NGNG names; "try not to break anything, but don't overengineer; we test later", so a plain atomic rename without transition names or shims.
- Also renamed (same AutoDeploy rename): `vaulted_controller_credentials_red_hat_subscription_org_id`, `..._red_hat_subscription_activation_key` and `..._godaddy_dns_api_token` (were `..._red_hat_subscription_ngng_*`, `..._godaddy_dns_ngng_api_token`; `playbooks/aap-infra.yml`), commit added after the implementation commit.
- Status: prepared locally, not pushed; pushed together with the AutoDeploy rename after the live AAP rename (needs per-run user approval).
- Version 2.0.9. Implementation commit: `52e57dd`.

## Separate demo automation from development — 2026-12-08 CET

- Decision: the demo automation host stays in AIOps, colocated with its
  matching AAP instance and hosting CCNG locally. General development uses a
  separate, recreatable host with no fixed placement and its own CCNG origin.
  Later memory sizing supersedes the initial demo allocation; concrete
  deployment values remain in private configuration and companion records.
- Final recovery clarification: use IaC and necessary information retrieved
  from the project repositories. This supersedes the earlier file/application
  backup baseline. No recurring backup job or full-chat-history restoration
  is selected. Optional one-off transfer tooling remains deferred and is not
  the source of truth.
- Information boundary: public-safe material belongs in public repositories;
  sensitive project information belongs in private companions, including
  necessary project documentation. Keep secret values encrypted under existing
  rules. Distill necessary chat and Beads facts into the appropriate existing
  project documents; Beads remains the live tracker. A private docs-internal
  directory is optional only when actual content needs it, not a new store.
- CloudCLI: retire it from AIOps only after BOTH clean CCNG redeployment on
  the NEW demo VM and successful AIOps demo functionality testing using it.
  Preserve current code/runtime until then; unrelated CloudCLI uses are out
  of scope. The gate retains the legacy path until the new demo works.
- Reason and tradeoff: development must be recoverable independently of the
  demo lifecycle. Repository-based recreation requires maintained IaC and
  sufficient project knowledge, rather than copying all accumulated VM data.
- Timing: exact user-message times are unavailable; final clarification
  recorded 2026-12-08 05:57:32 CET.
- Status: approved requirements, documentation only. No VM, name, inventory,
  DNS, live resize, service, provider or credential change is implemented. No
  recreation or CloudCLI-retirement implementation commit exists yet.
- Pending: concrete development IaC, complete classified project information
  and recreation verification. Development placement is intentionally
  unrestricted; no recurring backup mechanism is awaiting selection.

## nginx test and reload run on every run — 2026-12-05 CET

- Problem: test and reload were handlers. If `nginx -t` failed, the job stopped (intended). But the vhost file was already written, so the next run notified nothing and nginx kept the old config silently (happened on the first v34 deploy with the missing cache directory).
- Decision (user go-ahead 2026-12-05 to fix it): `aap-infra.yml` and `demo_website.yml` run `nginx -t` and a graceful reload as normal tasks on every run.
- Agent choice: unconditional reload instead of detecting a not-yet-loaded config (nginx offers no simple way to see what the running process loaded). Not idempotent on purpose; safe to re-run because the reload is graceful.
- Version 2.0.8. Implementation commit: `5001e26`.

## Release 2.0.7 tagged — 2026-12-05 CET

- Decision (user, 2026-12-05): release the current version with its current number.
- Done: annotated tag `v2.0.7` on commit `1707555`, pushed. No GitHub release page (the repo has none; `v1.0.0` is also a plain tag).
- Covers the lean rewrite and the first verified deploy on a test AAP (functional test and agent-down scenario passed).

## Sync block at the start of "AIOps - Deploy and test" — 2026-12-04 CET

User decision (2026-12-04 CET): the workflow starts with native Project Sync
nodes (AIOps Self-Healing, AIOps CaC) and an Inventory Source Sync node, in
parallel; then the job template nodes. Agent choice: the inventory source is
renamed "AIOps Inventory from Git" (unambiguous node lookup by name).
Private CaC `f8865ef` (0.7.0).

## Website jobs start without syncs — 2026-12-04 CET

User decision (2026-12-04 CET): the EDA-triggered website jobs must not be
delayed at all by syncs. Project *AIOps Self-Healing* no longer syncs on
launch (the deployer re-syncs it on every run); the five website job
templates use the new CaC inventory *AIOps Website* (hypervisor only, no
inventory source). Private CaC `b41ce85` (0.6.0); details and the copied
hypervisor values there.

## First v34 deploy: fixes — 2026-12-04 CET

Fixes found by the first deploy of 2.0.x on aap27-v34 (bead bead-wd-0gnz.45.17).

- 19:20 — containers.podman from Galaxy, pinned 1.21.2 (`bbca191`, private
  `f7541dd`). Why: it is not Red Hat certified (not in certified content on
  console.redhat.com; the hub sync of the certified remote failed with 'Not
  Found'); priority certified > community > raw. User decision "community
  then" (2026-12-04); the pin 1.21.2 (latest on Galaxy) is an agent choice.
- 19:29 — Website vhost: rate-limit zone `<site>_panic` and cache zone
  `<site>_cache` (`f04e046`). Why: nginx refuses one shared memory zone name
  for both `limit_req_zone` and `proxy_cache_path keys_zone` ("already
  declared for a different use"). Agent choice (names).
- 19:32 — `aap-infra.yml` creates `/var/cache/nginx/<site>` (nginx owner,
  0750, `httpd_cache_t`) (`cce485a`). Why: nginx creates only the last level
  of a cache path and the RHEL package ships no `/var/cache/nginx`; mode and
  label as the 1.8.1 docs (`archive/docs/07-audience-website-demo.md`).
  Agent choice.
- 19:35 — Vhost header comment naming the two zones (`f6ccec8`). Why: also
  needed to change the rendered file once, because the reload handlers of
  the runs that failed at `nginx -t` were lost and nginx served no AIOps
  vhosts (TLS "unrecognized name"). Open: a failed `nginx -t` still loses the
  reload until a vhost changes again. Agent choice.
  reload until a vhost changes again. Agent choice.
- 19:52 — `zabbix-config.yml` replaces the appliance's Admin password as the
  play's last API call and uses the password that works now (`6f3a20c`).
  Why: Zabbix ends the session on the change; `meta: reset_connection` does
  nothing for httpapi and community.zabbix 4.3.0 fails with `'auth'` on its
  re-login path. Agent choice (community module kept, no raw API).
- 20:00 — `claude-mcp.yml`: the delegated Zabbix token task logs in with
  `zabbix_mcp_user` (host var of zabbix) (`92b9d62`). Why: connection vars of
  a delegated task are templated as the delegated host, which does not see
  tra's group var `claude_zabbix_host`. Agent choice.
- 20:35 — The TRA reaches the AAP MCP server on the AAP VM (`c8f718d`).
  Why: `claude mcp list` failed with ECONNREFUSED on
  `https://aap27.v34.supercorp.at:8448/mcp`: the public name points at the
  hypervisor, which publishes only 443; the MCP certificate is from the
  AutoDeploy CA. `aap-infra.yml` (deployer infra, knows the CA and the
  internal domain) installs the AutoDeploy CA on the TRA and maps the AAP's
  public name to its VM address (DNS name of the reservation,
  `<VM name>.<domain>`, resolved on the TRA); Claude Code gets
  `NODE_EXTRA_CA_CERTS`. The 1.8.1 code used the AAP address plus the CA too
  (`archive/docs/01-aap-mcp.md`). Agent choice (no public MCP route, no
  verification off).
- 21:02 — Claude's permissions (dontAsk, MCP allow list, deny list) move
  from the workspace's `.claude/settings.json` to the account's user settings
  (`323c48f`). Why: the first agent-down run (job 177) had every MCP call
  denied; Claude Code 2.1.331 ignores `permissions.allow` of an untrusted
  workspace ("Ignoring 1 permissions.allow entry ... this workspace has not
  been trusted", reproduced locally) and headless runs never show the trust
  dialog. User settings are always read and also apply to CCNG sessions of
  the account. Agent choice (instead of writing hasTrustDialogAccepted into
  Claude's state file ~/.claude.json). Verified: agent-down run 194 fixed
  testserver1 by launching Deploy Zabbix Agent (job 198).

## WF4 review decisions, row by row — 2026-12-03/04 CET

Recorded 2026-12-04 CET from the review record `aiops-analysis/10-decisions.md`
(local, not in Git; bead bead-wd-0gnz.45.15). Every row is a user decision
(times = the user's message, CET) unless marked otherwise. This completes the
summary in "Lean rewrite (2.0.0)" (`76769b2`); rows that already have their own
entry are referenced. Public rewrite commits: `3280a2c` (Zabbix CaC, agent,
webhook, rulebook), `a07430e` (Claude/MCP), `73583dc` (infra, zabbix-legacy,
website), `53ca66f`/`d10c6e3` (test, requirements, TODO). Private CaC:
aiops-selfhealing-demo-secrets. "Not implemented" = no commit yet.

Demo behaviour
- 2026-12-03 13:55 — Website fault (Big Bad Button) stays EDA-only, like
  production: a fixed rulebook rule runs Restore Website Content, no AI. Claude
  is used for the separate agent-down scenario. Implemented in `3280a2c`
  (rulebook) and `73583dc`.
- 13:57 — Claude's freedom: no hint, no allow-list; the prompt does not name
  the fix and the single-JT hook goes; Claude finds the existing job template
  itself. Reason (user): it finds it every time. `a07430e`.
- 21:34 — Alarm context reaches Claude only through its prompt at run time
  (which alarm/host), never the fix. `a07430e`.
- 14:00 — Guardrail on Claude's AAP permissions (RBAC restriction of its user):
  not part of this demo yet, kept as a later idea. Not implemented.

Watching Claude sessions
- 14:00 — Claude's output is not pulled into the AAP job output: no polling,
  no wrapper script; running sessions are watched by attaching. The row also
  named claude.supercorp.at as a watcher (superseded at 14:04).
- 14:02 — CloudCLI (claude.supercorp.at) stays in scope as watch path;
  workspace CLAUDE.md section 7 changed (piping into AAP not required yet).
  Superseded at 14:04.
- 14:04 — CloudCLI dropped and marked legacy; CCNG is the only watcher. Old
  CloudCLI/Codex code is not carried into the rewrite (archived in `76769b2`).
  CLAUDE.md section 7 updated (workspace file, not in this repository).
- 14:06 — No claude.vXY (CloudCLI) deployment; prod claude.supercorp.at stays
  legacy until prod is redeployed. Each test environment gets
  ccng.vXY.supercorp.at on its TRA VM (tra.vXY), watching the local Claude/Codex
  sessions (CCNG's local-only rule); prod does not monitor test sessions.
  `a07430e` (named session), `73583dc` (ccng.vXY name and vhost).
- 14:14 — CCNG's deployment playbook (command-center-ng `ansible/`, not the
  app) is reviewed and leaned within WF4 because the demo needs CCNG on
  tra.vXY; pattern stays public playbook + example vars, CaC in
  command-center-ng-secrets. Implemented in command-center-ng `a005e20`
  (2.0.0-beta) and command-center-ng-secrets `2aabd55`.
- 21:36 — Codex is installed on the test TRA too (full CCNG incl.
  Coordinator); login restored from a vault-encrypted snapshot during deploy
  (pattern of assistant-team's native_auth_vault_restore). Open at the time:
  snapshot source and refresh-token sharing — resolved 2026-12-04 17:31 CET in
  command-center-ng-secrets `4214388` (workstation login, shared tokens).
- 21:36 — Codex is a CCNG prerequisite (Coordinator needs it), so the CCNG
  playbook installs Codex and restores its login, not the AIOps code.
- 21:39 — Each deployment keeps its own vault-encrypted Codex login in its own
  -secrets repository (CCNG: command-center-ng-secrets); no shared storage.
- 21:41 — ccng.vXY protected by Basic auth like zabbix.vXY, CCNG's own login on
  top. `73583dc` (proxy vhost).
- 22:46 — The lean CCNG deploy playbook goes only into 2.0.0-beta; the 1.x
  line (main) stays; CCNG CaC on command-center-ng-secrets main.
- 2026-12-04 11:24 — CCNG first-login password not deployed (the new CCNG
  enforces setting it at first login); old `command_center_first_password_setup`
  dropped, superseding the earlier "unattended password via custom credential"
  recommendation for CCNG; rest of the runtime blob becomes plain CaC values;
  per-instance entries aap27-test-16/17 replaced by tra.vXY settings.
  command-center-ng-secrets `2aabd55`.
- 11:25 — In this work only the CCNG Ansible deployment is rewritten; the
  CCNG application code is out of scope.

Zabbix
- 2026-12-03 14:21 — New Zabbix VM from the vendor's clean appliance (7.4.16),
  fully configured by CaC; Zabbix deployed within the AIOps repo pair, config
  in its own section of the AIOps CaC; production-copy clean-up code dropped.
  Corrected at 14:26: the legacy production copy is downloaded and started as
  zabbix-legacy.internal on 192.168.42.0/24 only (DHCP, not public) as
  reference for writing the CaC; the new Zabbix is public as
  zabbix.vXY.supercorp.at (DNS, certificate, vhost, Basic auth). Private
  `fc17851` (see its entry there), public `73583dc`, `3280a2c`.
- 14:28 — Zabbix CaC uses community.zabbix. New content priority from now on:
  Red Hat Certified and Validated first, then community collections, then raw
  API calls. `3280a2c`, `53ca66f`; private `52ebc2f`.
- 16:04 — Keep the custom JS webhook (20 lines, Basic auth to the AAP Event
  Stream). Reason verified: Zabbix's shipped Event-Driven Ansible media type
  sends no credentials, also in 8.0.0 (release/8.0
  media_event_driven_ansible.yaml, only a Content-Type header, lines 183-191),
  so it cannot post to authenticated Event Streams. User confirmed: stay on
  Zabbix 7.4 with the custom webhook. `3280a2c`
  (`playbooks/files/zabbix-event-stream.js`).
- 21:50 — Legacy Zabbix safety (replaces "stop zabbix-server"): zabbix-legacy
  runs normally; one libvirt network filter on its interface, from first
  boot, blocks all outgoing TCP 443 so it cannot reach any AAP or HTTPS
  webhook; 80/mail deliberately not blocked (user: 443 is enough). `73583dc`.
- 2026-12-04 07:41 — Legacy image download moves from AutoDeploy into the
  temporary zabbix-legacy playbook: see "Temporary zabbix-legacy downloads
  its image" (`5453380`).

MCP servers and Claude host
- 2026-12-03 16:07 — Custom code must live in the AIOps repository. Finding:
  the old code built the unmodified upstream repositories
  (rhel-lightspeed/linux-mcp-server, initMAX/zabbix-mcp-server) at pinned
  commits, so no custom MCP code exists. Use upstream sources/images pinned;
  any future local change goes into this repository, never cloned from
  elsewhere at run time. `a07430e`.
- 16:21 — linux-mcp installed the way Red Hat documents ("Using the MCP server
  for RHEL": Podman container image, or local uv install); no source build.
  Refined by recommendation 21:58 (RPM on RHEL 9.9+/10.3+, else Red Hat
  image). `a07430e`: image pinned by digest (TRA image older than 9.9).

Infrastructure
- 13:51 — Public DNS (rows 8a/8b): one A record + one resolution wait; all 8b
  extras dropped (3-type pre-read, read-back, NS discovery, per-authority
  polling, dead delete playbook, 229 filter lines). Reuse the lean pattern of
  AutoDeploy `playbooks/11-dns-record-publish.yml` (GoDaddy via `uri`, write +
  wait). `73583dc`.
- 14:27 — Website stays an nginx vhost directly on the hypervisor, no website
  VM (user: this is a demo environment). `73583dc`.
- 21:07 — Infra scope: permanent VMs zabbix (clean appliance), TRA (Claude, MCP
  servers, CCNG), testserver1; zabbix-legacy.internal only through a
  temporary playbook, dropped after the rewrite; plus hypervisor-side infra
  (list in the review chat). `73583dc`; deletion of zabbix-legacy in TODO.md.
- 21:34 — Reuse the Let's Encrypt account AutoDeploy registered on the
  hypervisor; no new terms acceptance. `73583dc`.
- 22:51 — VM definitions and DHCP reservations move into the AIOps CaC: see
  "VM reservations from the AIOps infra config" (`90f8845`).
- 2026-12-04 16:51 / 17:13 — Split DNS on the hypervisor (NetworkManager +
  dnsmasq, unique AAP names aap27-vXY): decided and implemented in AutoDeploy
  (its history, 0.11.0). Here still open: the proxied frontends use VM
  addresses until switched to names (TODO.md).

Secrets and CaC
- 2026-12-03 16:36 — Encrypted `myvars` in this public repository: values move
  to the private CaC, myvars is deleted, the website playbooks read the CaC;
  Git history left as is. Rewrite playbooks no longer load it (`73583dc`);
  the file still exists as `archive/myvars` in the read-only archive
  (`76769b2`); its key is kept in the private CaC until rotation.
- 21:03 — Secrets delivery like the Windows use case: native AAP credential
  types where AAP has one (Machine, AAP, source control), custom types only
  where none exists (Zabbix API, Event Stream login, Vertex/Claude); values
  from the private cac vault, one vault only. Private CaC (`7ace329`,
  `f176f62`, `63b5d44`).
- 22:01 — Secret rotation is not part of the rewrite (later, separate step);
  values move unchanged. TODO.md (`d10c6e3`).
- 2026-12-04 11:28 — Inline vault migration only for already reviewed
  deployment projects: AutoDeploy (secrets repo), Disconnected Windows
  patching, Active Directory, AIOps, CCNG deployment; the others
  (assistant-team, automation-orchestrator, RHEL-sniperpatching,
  intelligent-assistant, RHEL-ConfigAsCode, Elastic) at their reviews. AIOps:
  private `5443ce6`.
- 11:47 — How CaC values reach AAP: see its own entry (implemented `53ca66f`,
  private `5443ce6`).
- 11:55 — Job-written state leaves AutoDeploy's Inventory 10: AutoDeploy only,
  see its history.
- 16:39 — Removing objects from CaC: future way B (a job deletes absent-marked
  objects, verifies, removes the entries from Git); until then set absent, run
  the job, delete the entry by hand. TODO.md, bead created.
- 16:40 — Not sensitive, plain YAML: Red Hat subscription org ID and client ID,
  Vertex project ID, registry and Zabbix user names; their secret counterparts
  (activation key, client secret, Google login file, passwords) stay inline
  `!vault`. AIOps: private `5443ce6`.

Process
- 2026-12-03 21:05 — Presenter extras (Zabbix map icons, AAP jobs dashboard
  JS) dropped from the rewrite; nice-to-have TODO (TODO.md + deferred Beads
  task). `d10c6e3`.
- 21:58 — Task-level recommendations 1, 2, 4-14 (`15-open-decisions.md`,
  local) accepted as recommended: button proxy include written by the website
  job; infra registers VMs with the rhc role, destroy unregisters; Zabbix CaC
  as AAP job after content; one action on host group AIOps Demo; short agent
  timeout from the legacy value; read-only Zabbix MCP user (vaulted); no
  monitoring toggle; curl --resolve health check; always arm on Enable;
  linux-mcp via Red Hat RPM on RHEL 9.9+/10.3+ else Red Hat image; claude -p
  with a saved named session as CCNG account; CCNG JT without own
  inventory/credential inside the AIOps workflow; ccng.vXY frontend built by
  AIOps infra. Implemented across `3280a2c`, `a07430e`, `73583dc`; CCNG JT in
  command-center-ng-secrets `2aabd55`. Recommendation 3 (stop zabbix-server in
  the legacy copy) was replaced by the 21:50 decision (443 block).
- 22:20 — Major versions: AIOps stays 2.0.0 (agent choice, accepted by the user
  to avoid rework); MAJOR bumps are user decisions from now on.
- 2026-12-04 17:10 — Order of work: finish the AIOps rewrite first (incl. the
  CCNG deployment rewrite, inline vault and Git-sourced inventory values),
  then the first AIOps deploy on v34 and the functional test. First deploy:
  not recorded yet.

## Integration: functional test, requirements, deploy order, Git inventory — 2026-12-04 CET

Implementation `53ca66f` (private CaC `5443ce6`, AutoDeploy catalog `34570de`),
bead bead-wd-0gnz.45.17:
- `playbooks/functional-test.yml` (policy: an automated functional test):
  presses the button through nginx and requires outage, EDA restore, Zabbix
  recovery with a newer trigger change time, re-armed button and the three
  successful jobs; `uri` and `ansible.controller.job_list` only. The
  agent-down scenario stays a manual test (minutes, model call).
- `collections/requirements.yml`: every collection the playbooks use,
  certified first; community.zabbix 4.3.0 with its dependencies pinned as
  in the hub sync; community.general 13.5.0 and community.libvirt 2.4.0 as
  in AutoDeploy (agent choice: the base hub's version instead of the old
  11.4.0). containers.podman as a range until the first hub sync shows the
  certified version (agent choice, TODO).
- Deploy workflow order (private CaC "AIOps - Deploy and test", agent
  choice within the user's list): Deploy Zabbix Agent -> Enable Demo
  Website -> Configure Zabbix -> Claude and MCP -> CCNG -> functional test.
  Agent first so Zabbix never sees testserver1 without an agent (an
  "agent not available" problem would start Claude before it is
  installed); website before the Zabbix configuration (rewrite part B: no
  restore during the deploy).
- Git inventory (user decision 11:47 CET): the website's public name is
  derived from `aap_hostname` of the AAP credential (one Git inventory for
  every target AAP), so the website job templates carry "AIOps AAP API".
- The deployer's infra node runs `playbooks/aap-infra.yml` (catalog entry
  `infra_repository`/`infra_ref`/`infra_playbook`, like Windows and AD).

## How CaC values reach AAP: Git-sourced inventories, manual apply for objects — 2026-12-04 11:47 CET

User decisions (2026-12-04 11:47 CET, recorded in all affected repositories; not yet implemented):
- Format: configuration as plain YAML; each sensitive value as an inline
  `!vault` value (vault IDs unchanged); secrets only in credentials, never in
  inventory variables.
- Inventory values that jobs read come from AAP inventories with a Git source
  on the private repository and "update on launch", so jobs always use current
  Git values without an apply. These values move into standard Ansible
  inventory files.
- AAP objects (job templates, credentials, projects, EDA objects) keep coming
  from a manual CaC apply / deployer run for now; no webhook.
- Prerequisite: state written by jobs leaves the Git-sourced inventories
  (bead-wd-0gnz.50).
Alternatives considered: manual apply only (drift until someone applies),
webhook-triggered apply. Research: CoP aap_configuration_template, Red Hat
"controller config as code pipeline" blog, AAP 2.7 docs (local notes).

## Temporary zabbix-legacy downloads its image — 2026-12-04

User decision (2026-12-04 CET): the legacy production-copy image is no
longer downloaded by AutoDeploy; the temporary `playbooks/zabbix-legacy.yml`
downloads it before creating the overlay; why: only this playbook uses it.
Same method as AutoDeploy's image download stage
(`22-images-download.yml`): `rclone copyto` with the Drive remote that stage
configured on the hypervisor (root's default rclone configuration, not
copied), AutoDeploy's shared `images_download_timeout` and
`images_rclone_*` values read from its inventory via
`autodeploy_secrets_dir`, `creates` to skip a present file, and the pinned
SHA-256 from `zabbix_legacy_vm.image` (use case CaC). A corrupt file must be
deleted by hand. No free-space check (one image; AutoDeploy's stage keeps
its own). Commit `5453380`.

## VM reservations from the AIOps infra config — 2026-12-03

User decision (2026-12-03 CET): the AIOps VMs' DHCP reservations belong to
this use case, not to AutoDeploy. `playbooks/aap-infra.yml` reads them from
`aiops_infra_vms` (mac, ip) of the use case's aap-infra config and adds each
as a DHCP host entry of the internal network before creating the VMs, with
`community.libvirt.virt_net` `command: modify` (verified in 2.4.0: adds or
updates a `<host>` entry matched by MAC, live and persistent, no change when
name and address match; no raw `virsh net-update` needed). The entry's name
lets the network's dnsmasq answer `<name>.<domain>`, so the AAP inventory
hosts carry DNS names; `playbooks/zabbix-config.yml` registers testserver1's
agent interface by DNS name (useip 0). zabbix-legacy keeps a DHCP address.
Commit `90f8845`.

## Lean rewrite (2.0.0): old code archived — 2026-12-03

User decisions (2026-12-03 CET, WF4 review, beads bead-wd-0gnz.45.15/.16):
review and rewrite the AIOps use case like the Windows use case (overview
with necessity rating, row-by-row decisions, task-level analysis, lean
rewrite, deploy to test AAP v34, functional test). The full decision list is
recorded in the review notes (`aiops-analysis/10-decisions.md`, local) and
summarized here as the rewrite lands. Main points: Zabbix from the clean
vendor appliance 7.4.16 configured by CaC with community.zabbix (legacy
production copy only as read reference, outgoing 443 blocked); website stays
EDA-only on the hypervisor; Claude finds the fix itself (alarm context in the
prompt); CloudCLI dropped, CCNG on TRA is the only watcher; native AAP
credentials where available, custom types otherwise, one vault; content
priority certified/validated > community > raw API. The encrypted `myvars`
leaves the public repository with the rewrite; secret rotation follows later.

This commit moves the 1.8.1 code into `archive/` unchanged (read-only
reference).

## Retire only the owned TRA consumer through its normal target-local job — 2026-11-16

Implementation `125abb313b56b120f1ba383a44cad0df1ab86ecd` (deployment1.8.0) adds a fixed-TRA subscription
retirement playbook for Source's separate workload teardown. It reuses the
existing target AAP Machine/Vault credential path, confirms the exact selected
instance, directly checks native UUID/machine ID and requires the root-only
consumer ownership receipt. After native unregister it proves identity and
consumer-certificate absence, persists successful retirement and returns exact
job/template/project-revision evidence. Source must verify that actual job before
removing the helper's definitions or the TRA disk. No appliance connection,
new credential type, AAP rollback or VM removal is introduced by this helper.

Foreign/copied consumers and ambiguous interrupted unregisters remain preserved.
An already verified owned retirement can be repeated without another external
unregister. The fresh-capture CaC append keeps the existing inventory/project,
fixed `tra` limit and credentials, requires only exact-instance confirmation and
retains a 600-second normal job timeout. Owned tasks retain the owner's temporary
visible logging direction. No job is launched merely by publishing the code.

Two native Ansible fixture flows prove one exact unregister plus idempotent
retry, and refusal of a different consumer receipt. Together with logging policy
they passed under cached Core2.20; native flows also passed under local Core2.21.
All external CLI paths were redirected into temporary fixtures. These results
are offline qualification; live Source ownership and same-AAP redeploy remain
separate acceptance gates.


## Clarify frontend and deployment version history — 2026-11-16

Presentation implementation `0ed10dc8a1ea29cb3978a46551fffab553793fdd` changed
the README's frontend version from 1.6.8 to 1.7.0 and added the projector view.
Its README still identified deployment release 1.6.3 separately. Later,
subscription implementation `8c352cf7d67329770649b3b529f320ccabed019d` advanced
the deployment working version from 1.6.20 to 1.7.0. Both historical changelog
headings used the same number without naming the component.

The headings now identify Frontend and Deployment, retaining both original
numbers, dates and change descriptions. The README's frontend version remains
1.7.0; deployment documentation advances to 1.7.6 under the existing convention.
This clarification preserves runtime files, source qualification and actual
publication and deployment acceptance states.

## Preserve temporary visible logging for subscription tasks — 2026-11-16

Implementation `a6a7362c3450dd3e85dd4c2aafbb777f56f0c7db` (deployment version1.7.4) applies the owner's
existing `no_log: false`-until-clean direction to all owned subscription tasks,
includes and blocks. This corrects the new feature's logging defaults to the
existing explicit instruction; it changes no ownership, native identity,
registration, repository or retirement behavior. Vendor certified-role masking
and native credential-field redaction remain. Raw outputs stay in private AAP
or protected local evidence and are redacted in reports.

Exact parsed-YAML comparison against `caf02817d07626df7196565d52863ca49462c06b`
proved the three maintained task files differ only in `no_log` fields. Eleven
policy and native wrong-identity/refusal/retry tests passed under cached Core2.20
and local Core2.21. Live registration and workload teardown remain unverified.


## Recheck actual TRA SMBIOS identity inside the subscription lock — 2026-11-16

Implementation `be1bdc055a9c8d0fd17450a7796b2fa7c8c95aac` (deployment version1.7.2) adds a direct native SMBIOS
UUID and machine-ID equality check before subscription owner reads. Source
already proves the domain UUID and normal guest access checks the machine ID;
the extra in-guest equality closes the copied-machine-identity case at the
actual consumer operation. Registration and retirement share the same checked
reader and existing native lock. Wrong UUID or machine ID fails before reading
or modifying registration. No new connection, bootstrap or adoption is added.
Thirteen focused tests passed in the existing cached Core2.20/certified1.120.5
runtime, including both native refusal cases. Live exact-clone readiness and
consumer registration remain separate acceptance gates.


## Retain native TRA consumer ownership before repository changes — 2026-11-16

Implementation `8c352cf7d67329770649b3b529f320ccabed019d` (deployment version1.7.0) keeps the existing
certified subscription registration route and writes one root-only native owner
receipt after successful consumer identity verification. The receipt binds the
selected instance, guest UUID, authenticated machine identity and exact native
consumer name/UUID. It is saved before repository enablement because a later
repository error must not make a genuinely registered consumer unowned on retry.
The two repositories retain `purge: false`; Insights and unrelated repositories
are preserved. Native subscription operations share one bounded lock.

The approved minimal VM creator's recovery and normal upstream modes both
require updates disabled, so the AIOps registration remains the first registrar
on that maintained path. A separate full VM environment can register earlier;
this change does not infer ownership for that different path or for copied
golden-image registrations. Preexisting unproved consumers and ambiguous
unregister interruptions fail closed. There is no force registration or receipt
fabrication. Matching Source teardown/template adoption and live acceptance
remain separate work.

Qualification used the already cached certified collection1.120.5 and official
Core2.20 runtime:12 focused tests passed, including real atomic receipt writes
followed by a simulated repository failure and a validated owned retry. Local
Core2.21 checks also passed. No registration, teardown or redeploy was launched
for this qualification, and no DNS implementation bytes changed.


## Complete AIOps public DNS v3 registration and guarded retirement — 2026-11-16

Implementation `ca3e66187751b7b7a305d8254c953ad4a75e78b8` (deployment version
1.6.19) migrates the two remaining public provider consumers: the existing
website infrastructure and monitoring frontend tasks. Their public playbook,
runtime Vault and existing job-template interfaces remain. The earlier Hactar
and AAP provisioning migration did not change these separate application tasks.
An audit of the maintained public projects found no further active legacy
provider endpoint; old duplicate worktrees are not separate implementations.

The workload-local contract reads complete selected A/AAAA/CNAME v3 pages,
requires the exact selected zone/name/address identity and refuses incomplete
pages, aliases, alternate IPv6, duplicate A records or another address. Creation
uses one POST; owned TTL reconciliation uses the individual record ID. No
uncertain POST is replayed automatically. Exact provider readback is followed by
bounded native authoritative readiness because API readback alone did not
establish served publication in the related provider qualification. Existing
zone-apex NS discovery must agree with provider NS records; nameserver addresses
are resolved separately, then every literal authority must return the direct
selected A in the same nonrecursive AA/NOERROR round. There is no unconditional
publication sleep. The original callers' public DNS gates, HTTPS, certificates,
nginx rollback, ownership, pinned identities and other YAML fields are unchanged.

The same contract supplies deletion for the separately requested workload
teardown. Its caller must first validate selected deployment ownership, then
confirm the exact hostname. It captures and immediately rechecks all record
contents and IDs before a single exact-ID DELETE, accepts already-absent provider
responses and requires selected A/AAAA/CNAME absence afterward. Observed drift
is refused; this is not a claim of atomic provider compare-and-swap. Check mode
performs reads but neither writes nor selected-name DNS queries. Ownership
metadata must remain until native cleanup and absence checks succeed.

All 17 focused provider/readiness/retirement tests and nine existing website
identity/template tests passed in the cached Core 2.20.10 runtime, without
external networking, host mounts or installations. The added delete-check-mode
branch was independently requalified in the same cached runtime. Locally,
14 native cases and three parser cases also passed with Core 2.21.5. Tests use
actual Ansible URI/include/command tasks with deterministic HTTP/DNS fixtures;
they cover conflicting ownership, uncertain acknowledgement, ID races,
negative-to-positive authorities, exhaustion before recursive leaf lookup,
strict parsing, redirects, idempotence and preservation of unrelated records.
A semantic inverse confirmed both complete non-DNS wrapper subtrees unchanged.

The matching private CaC raises the existing Enable Website timeout to 3600
seconds; monitoring's existing 7200-second bound remains. Its separate owner
reported no hardcoded legacy provider endpoint in decrypted CaC/runtime inputs.
Those CaC changes, live temporary-name qualification, publication, AAP project
synchronization and fresh deployment acceptance are separate gates. No live
provider or infrastructure change was performed for this implementation. Version
1.6.20 links this implementation and its qualification without runtime changes.

## Separate retained phases and preserve successful diagnostic metadata — 2026-11-16

Implementation `02d93ca987ae4580c834b2237ea2086305d30657` (deployment version 1.6.17)
changes the existing report formatter after a successful functional rehearsal
retained phase findings/conclusions in the same AAP output item as the following
announcement, and the final phase together with the incident report. It splits
only the retained presentation after matching findings and conclusion markers,
preserves every original character and its order, and keeps the final report's
repeated phase summaries together, including optional final-report headings and
the next investigation cycle. Existing completion-time rendering is used;
no new model turn, phase handoff or live-streaming implementation is introduced.
The original rehearsal's presentation gap remains explicit.

After the existing independent child, service and fresh-monitoring checks pass,
the existing successful recovery artifact now includes the same bounded diagnostic
filter already used on failure. It retains at most 64 ordered allowed tool names,
assistant-message positions and returned/error metadata, plus total/omitted counts.
It excludes arguments, raw tool results, model prose and credentials. A returned
result does not prove successful effects. The original empty native CLI event
result has an unknown cause and cannot be recovered from retained text messages;
no Controller limit or global setting is changed to manufacture missing evidence.

The entire runner YAML is semantically identical except for the successful
artifact field. Python behavior outside the formatter is unchanged. CLI argv,
prompt, permissions, four-phase instructions, lack of an owner turn cap and the
600-second hard bound remain intact. All 18 focused tests passed in cached Core
2.20.10, including actual Ansible debug-loop and set-stats tasks, payload-canary
exclusion, bounds, both investigation cycles, optional final-report headings,
existing CLI and native protocol checks. Separately, the actual protected
five-message fixture was qualified locally with Core 2.21.5 and produced nine
items with exact concatenated text and the
complete final report preserved; environmental text was not copied into tests.
The existing native recovery postcheck's six scenarios also passed with local
Core 2.21.5 and already installed Controller 4.8.11, without installing dependencies.
These focused source checks do not establish a complete fresh deployment or live
post-fix output. The next full deployment must consume and verify both changes;
no additional fault or model run is performed merely to obtain logs. Version
1.6.18 documents this implementation and qualification without runtime changes.

## Reconcile selected Linux release metadata before monitoring import — 2026-11-16

Implementation `abe7de546e0f325722239ea152f24ddd31b04878` (deployment version 1.6.15) prevents an
existing importer from replacing current Linux release metadata with its older
Source inventory copy. The observed deployment stopped at the unchanged full
firewall comparison after the importer rendered from that stale copy. The
failed run remains recorded; a metadata-only repair and normal supported retry
restored functional deployment.

Before the existing child import, the monitoring play now compares the bound
Source hypervisor with the complete CaC policy already checked against native
firewall state. It fills only missing selected testserver and TRA releases,
preserving order, all other variables and production protections. It reads the
TRA's own saved workload row and requires its connection, managed-guest record
and MCP declaration to agree. Unknown guests or other drift stop the import.
The appliance's exact declared gateway HTTPS application grant remains separate
from the Source base policy. Complete preimage and readback checks detect
observed API races without claiming atomic compare-and-swap.

The existing API connection, credentials, importer, transport and native firewall
guards remain. Current metadata needs no write or extra TRA lookup. All 25
focused tests passed in cached Core 2.20.10, including native import sequencing,
owner and API refusals, literal preservation and existing firewall/rollback
cases. The literal test now checks actual untrusted-template behavior instead
of an obsolete wrapper-class assertion. A review caught and corrected an
initial fixture assumption that MCP provenance lived on the hypervisor row;
the final native qualification uses the actual separate TRA-row layout.
The automatic omission branch still needs fresh-installation live acceptance.
Version 1.6.16 documents this implementation without changing executable code.

## Align website DNS readiness with the observed negative cache — 2026-11-15

Implementation `9adfd92bdd44e351a1e9126d3d069a1df4d9be63` (deployment version
1.6.13) changes the website's existing whole-probe retry count from 30 to 65,
matching the monitoring frontend's already documented allowance for the
controlled zone's 600-second negative cache. A fresh website deployment reached
its saved 300-second Controller deadline during DNS readiness. A subsequent
authenticated read found the correct IPv4 address at both authoritative
nameservers while the hypervisor's normal resolver still returned NXDOMAIN.
The timeout prevented certificate and final HTTPS verification; the failed
attempt remains historical evidence.

Keep the same resolver, four-query batch, ten-second delay, selected-address and
absent-IPv6 checks. Return as soon as the original condition passes. The 650
seconds of retry delays exclude DNS query time and later certificate, nginx and
HTTPS work. The coordinated private CaC therefore gives only Enable Demo
Website an 1800-second overall deadline through its normal importer. That saved
Controller deadline is the hard limit; retry arithmetic is a nominal allowance,
not a guarantee of elapsed time. No cache flush, resolver fallback, new job,
credential, VM operation or monitoring release is introduced. Existing
Agent/Claude runtime guards and the removal of the turn cap remain unchanged.

The updated existing fixture and related website checks passed all 21 tests in
the cached Core 2.20.10 execution environment, including real Ansible target and
curl-hostname checks. Full website playbook syntax passed in that environment.
Scoped strict production lint passed with ansible-lint 26.8.0 and Core 2.16.19.
The ordinary receiving CaC import and normal website retry must still establish
trusted HTTPS readiness. Version 1.6.14 records this implementation and its
qualification without changing executable behavior.

## Verify the original workflow after removing the turn cap — 2026-11-14

Implementation `53a86be`, published with documentation at `368e397`, passed a
normal live run of the original Claude workflow. Claude automatically selected
and ran the existing agent-repair template, completed all four phases and
returned successfully. Independent native acceptance confirmed the intended
service active, fresh monitoring and recovery of the original trigger, with
zero failed or unreachable events in the successful parent. The separate
website EDA restore and rearm flow also passed. Test activations were stopped
after the checks.

No handoff or replacement verification architecture was applied. Earlier
failures remain historical evidence. This documentation checkpoint distinguishes
recovered functional acceptance from the owner's still-required uninterrupted
fresh installation and both demo runs. Exact private identities and job records
are retained only in the companion repository's encrypted evidence.

## Remove the turn cap at the owner's direction — 2026-11-14

Implementation `53a86be` (deployment version 1.6.12) removes `--max-turns`
entirely from the existing agent invocation. The owner explicitly stated that
the previous turn cap was not their decision and instructed its removal after
the parent run exhausted it despite a successful native repair and independently
confirmed monitoring recovery. The earlier 24/48-turn limits were implementation
choices and are not current requirements.

Claude retains the original investigation, AAP repair, verification and incident
report sequence. The proposed handoff of Phase 4 verification was not approved,
published or applied. The existing runtime timeout, native permissions, saved
repair/target checks, independent acceptance checks and maintained workspace
instructions remain unchanged. No encrypted CaC field defines this CLI flag;
the existing project source update supplies the changed launcher.

Twelve focused tests passed in the cached Core 2.20.10 EE with the declared
Controller collection 4.8.11, including actual native argument rendering without
a turn cap, refusal of failed children and stale monitoring, identity/TLS checks
and protected failure output. Syntax and whitespace checks passed. The synthetic
failure fixture keeps private canaries outside task-source excerpts. These are
source checks; the original full live workflow still requires its actual rerun.

## Preserve optional null Google account metadata — 2026-11-14

Implementation `76b86f0` (deployment version 1.6.11) corrects the selected
Vertex preflight after a real deployment stopped on optional null `account`
metadata. Google authorized-user credentials require the client and refresh
fields; account metadata is optional. Our existing validator incorrectly
required every supplied ADC value to be a string. Accept null only for that
optional field and preserve the complete ADC. Required authentication and quota
fields, approved provider/endpoints, ownership and conflict checks remain in
force. No credential, provider, permission or deployment architecture changes.

Eight focused Vertex/workspace tests passed in the cached Core 2.20.10 EE,
including real native preflight with null metadata, idempotent provisioning,
conflict/race refusal and workspace protections. The empty-string test fixture
also now retains an actual empty string through Ansible's loader. A protected
read-only check of the failed job's saved runtime passed the corrected validator
and confirmed both the complete ADC and input remained equal to their original
values. The live deployment retry and functional demo acceptance are separate.

## Add the supplied visualization preview to the README — 2026-11-14

Recorded 2026-11-14 07:27 UTC; the exact user-decision time was not captured.
The owner requested the supplied AIOps visualization screenshot in this project's
README as well as the personal project page. Keep the exact original PNG bytes
in `docs/screenshots/visualization.png` and show a modest 640-pixel-wide preview
beside the existing walkthrough introduction. Its click destination is the
supported `#step=1` URL, so the walkthrough starts from the beginning even though
the screenshot depicts a later step.

This is a documentation/image addition only. Visualization source, deployment
automation, version metadata and publication workflows are unchanged. The image
is reused without resizing or regeneration; no tool or dependency is installed.
Implementation commit: pending the coordinating agent's commit and publication.

## Manage Zabbix as an API-only appliance under network isolation — 2026-11-14

Implementation `b13e240260ffce761d945321b9fb9f22aeab4a58` (1.6.10) removes
connections and command execution over SSH inside the appliance. The owner
requires appliance management through its private API; hypervisor VM lifecycle
and reverse-proxy management remain in their existing playbooks. Native domain,
disk, MAC, network and lease checks plus successful API authentication establish
ownership. Source inventory retains a disabled metadata-only appliance row.

The owner selected network isolation before boot instead of a separately
prepared appliance baseline. Existing enforced firewall policy blocks Internet
forwarding, and the deployment refuses a selected appliance with a release or
HTTP/HTTPS exception. Inherited monitoring and notifications are disabled through
the API; only the selected demo is configured. Internet forwarding remains
blocked afterward. Original saved images and protected authentication material
are preserved; offline account/key/sudoers injection and service masks are removed.

Twenty-one focused tests passed in the cached Core 2.20 execution environment,
including the real-Ansible pre-boot guard, native firewall caller/failure cases,
tagged runtime values, API reconfiguration and CaC publication. Syntax and
whitespace checks passed. These are source regression results; correction of an
existing older clone and complete live demo acceptance remain separate.

## Preserve literal nested runtime data on Core 2.20 — 2026-11-14

Implementation `c7531e577e2449f5bc67100baa20a68ba4e8d4e8` (deployment version 1.6.9) fixes runtime loading
when selected settings contain a nested list. The native Vault loader supplies
Ansible lazy lists; recursively calling `wrap_var` tried to reconstruct their
internal type, which Ansible prohibits. Copying mappings and lists into ordinary
data containers and preserving literal scalar values keeps credential text from
becoming another template. Namespace, reviewed-field and schema checks remain
unchanged, as do Vault credentials, ciphertext transport and temporary cleanup.

A native encrypted fixture with a nested activation-key list reproduced the
exact failure before the fix. All ten runtime-loader tests then passed on actual
Core 2.20, covering literal canaries, invalid settings and cleanup. The same
protected saved deployment input also passed native Vault loading and all
selected bindings offline. No credential or encrypted configuration change was
needed. This establishes the loader repair; live website deployment and complete
monitoring/self-healing acceptance require their normal deployment jobs.

## Validate the normal bounded agent workflow without changing its budget — 2026-11-10

The later v17 event-driven acceptance test passed on source
`41166495d72264e882bafe9ec2721649b0d70d9e`, containing diagnostics implementation
`02627ba8ff0044d89b8abad92a62177f5f0973c6` (release 1.6.3). One correlated EDA
event launched the normal bounded invocation, which succeeded in 342.760 seconds;
its selected saved repair succeeded in 12.318 seconds. Native target and
permission checks passed, with saved inputs and no launch overrides. Independent
checks confirmed the active agent service, a fresh agent ping and recovery of
the original trigger. Final readback found both test activations disabled and
stopped, and no active test jobs.

The 48-turn limit, 600-second timeout, native permissions and recovery checks
were unchanged. This validates the service-outage workflow on that tested source;
it does not explain the earlier turn-limit failure or prove that diagnostics
fixed its cause. Package-removal recovery, production migration, teardown and
successor reinstallation are outside this result. Only documentation changes
follow this acceptance checkpoint; executable content and selected data remain
unchanged.

## Keep safe evidence when a bounded agent invocation fails — 2026-11-10

Implementation `02627ba8ff0044d89b8abad92a62177f5f0973c6` is deployment
release 1.6.3. A controlled test successfully repaired its selected agent and
cleared the original monitoring alert, but the parent invocation reached its
48-turn limit. Protected Controller output retained only the failure marker,
so it could not establish how the agent spent those turns. Repeated polling
is a source-based hypothesis, not a verified cause.

The existing failure report now derives a limited summary before the protected
invocation output is discarded. It includes allowed tool names, assistant-message
ordinals, counts and returned/error outcomes. Unknown names are replaced and
arguments, results, model prose and correlation IDs are omitted. Detail stops at
64 calls, with omissions and malformed records counted. A returned tool response
does not establish that its requested operation succeeded. The invocation still
fails, and its 48-turn budget, timeout, native permissions and independent
recovery checks are unchanged. No transcript store or additional model run was
added.

All 15 focused runner regressions pass, including actual Ansible failure-output
rendering with secret canaries, malformed correlation and bounded summaries.
Strict offline production lint passes for four encountered files; whitespace
checks and independent review pass. At implementation time, this patch improved
the next failure's diagnostics without claiming another successful live test.
The observed service and alert recovered, both test activations were disabled
and stopped, and no test jobs remained. The later acceptance result is recorded
above; the earlier exhaustion cause remains unproved.

## Match the importer's optional logging survey choice — 2026-11-09

Implementation `3340275a99cb4e801f658210d541becff7e1eac2` is deployment
release 1.6.2. Inspection of the existing importer survey found an optional
multiple-choice input with string choices and the string default `false`. The
producer now supplies that exact string instead of a YAML Boolean. This is
preventive request/schema alignment, not a newly observed live job failure.
The survey, saved defaults, selected targets, credentials and protected logging
remain unchanged.

The existing producer fixture now uses that same generic survey schema and
requires the launch value's type, declared choice and default. Its success case
rejects the prior Boolean, then passes with the one-value correction. All four
focused producer cases pass; scoped strict production lint, deployment syntax
and whitespace checks pass. Controller calls remain substituted in fixtures.
No API, private configuration or runtime change occurred during preparation;
the normal AAP retry remains the live verification step.

## Parse Controller lookup text at the native YAML boundary — 2026-11-09

Implementation `df2f278b3dfc9edd6985bbe907812a74245b6e71` is deployment
release 1.6.1. The normal Zabbix run passed native guest authentication and stopped
while preparing its source record, before any source-host write or child import.
Replaying the saved configuration, provenance and source inventory as plain JSON
passed; applying Ansible's native lookup wrappers to those same values reproduced
LibYAML's TypeError. Inventory-variable text was `AnsibleUnsafeText`, while the
native parser requires a base string. Ordinary string conversion retains this
wrapper and is insufficient.

The filter now strips only that outer lookup-text marker immediately before the
existing native YAML loader. The returned mapping remains protected, including
literal values. Target, inventory and VM ownership/collision checks are unchanged;
no API operation, credential, lookup result shape or schema changed.

Actual saved inputs pass after the fix with plain, lookup-marked and fully marked
values. Four producer regressions and four configuration/provenance checks pass;
scoped strict production lint covers twenty encountered files, and syntax and
whitespace checks pass. Producer fixtures now include an unrelated existing host,
marked lookup text, literal preservation and explicit conflicting-UUID rejection.
The previous empty-inventory success fixture never exercised the parser boundary.
Controller operations are still substituted in fixtures, and a normal AAP retry
remains required for live acceptance. No private data or deployed host changed
during this local repair.

## Reuse native inventory and the existing importer for fresh Zabbix ownership — 2026-11-09

Implementation `08a93bf8f4e2f3e1198d32315f5e905c40a1466b`, deployment release
1.6.0, completes the source path for saving an authenticated new Zabbix VM before
its permissions open. The owner selected configuration inside the existing
per-instance VM definition. Native Controller lookup, host, group and job-launch
content preserve source variables and placement members and invoke the existing
CaC importer with its saved credentials. No additional publisher, credential
type, service, helper or Job Template was added.

The parent waits without a firewall lock, reloads the imported host and protected
runtime values, verifies the selected owner and refreshes the policy cached before
cloning. This prevents a running job's original inventory and Extra Variables
from hiding the newly saved record. Existing native target, guest identity,
production exclusion and firewall checks remain in force. The matching importer
and protected layout/common-source pins must be upgraded together while affected
jobs are stopped.

Three native Ansible producer fixtures, nine runtime/Vault checks and four Zabbix
configuration/provenance tests pass on the combined source; matching importer
checks cover 39 settings/publication and five native policy cases. Scoped strict
production lint, syntax and whitespace checks pass. Controller operations are
substituted in producer fixtures, so a normal fresh-clone AAP deployment and
monitoring/recovery acceptance remain unverified. Published MCP and CloudCLI
corrections are preserved unchanged.

## Use the existing Linux dependency-wheel option and independent CloudCLI accounts — 2026-11-09

Implementation `efb8f40b6904a4b0136db733867579d27de8cd68`, deployment release
1.5.2, combines two focused corrections onto published 1.5.1 without changing
source revisions, runtime-secret storage or deployment entrypoints.

The normal Linux MCP build passed the earlier SELinux source-label step and
reached application installation. Its protected build log showed the image's
Rust 1.92 compiler could not build dependency crates requiring Rust 1.97.
The same pinned upstream recipe documents `BUILD_FROM_SOURCE=0`; the existing
Podman command now supplies that option only for Linux. It removes forced
source-only dependency installation while still building the application and
container from the pinned public source on TRA. Zabbix's full build command,
trusted downloads, protected failure output and temporary-source cleanup are
unchanged. No compiler installation or generic build-argument setting was added.

The CloudCLI preflight incorrectly required one of the two explicitly selected
application accounts to equal the existing SSH/MCP transport account. These
accounts serve different purposes. Removing that one membership assertion lets
the declared application accounts remain independent while preserving instance,
account, private-listener and required-input checks.

Six native MCP build fixtures, ten CloudCLI fixtures and nine runtime/Vault
checks passed on the combined source. The fixtures verify Linux's rendered
argument, Zabbix's unchanged command, protected build failure visibility and
cleanup, and a distinct transport account. Scoped strict production lint passed
across five encountered files; the known local community.general/core
compatibility warning remains recorded. Combined-playbook syntax and diff
checks passed. These are local tests: the corrected container build, private
MCP protocol and CloudCLI installation/service still require live acceptance.

## Label the temporary MCP build context for enforcing SELinux — 2026-11-09

Implementation `e191394537506cbf2c4def9fc85e7d05ca870803`, deployment release
1.5.1, is integrated onto the reviewed optional CloudCLI 1.5.0 preparation at
`8e899273ae51ae49dc79942d4c6397a5d0209383` without changing that functionality.

The retained failed-build output showed execution of the mounted RPM-install
script was denied. A corrected, identity-verified read-only diagnostic found
the enforcing SELinux AVC: `container_t` could not execute the source script
labeled `user_home_t`. The pinned source already tracked an executable script,
and the inspected home/container-store filesystems had no noexec restriction.

The existing runtime path now uses native file attributes to label only the
job-created public source checkout `container_file_t`, recursively without
following symlinks. This changes neither file owners/modes nor home/storage
labels or SELinux policy/enforcement. Only that label operation uses root;
the unchanged upstream recipe still builds under the existing unprivileged
runtime account. Failed labeling stops before the build and retains normal
temporary-checkout cleanup. Private failure logs and runtime-secret separation
remain in place.

The combined source passed five native MCP build fixtures, nine CloudCLI
fixtures and nine runtime/Vault checks. The labeling fixture checks the exact
scope and ordering without relabeling the operator host. Strict production lint
passed across 16 encountered files, with the existing local collection/core
compatibility warning retained; combined-playbook syntax and diff checks passed.
Registration/repository/package preparation had passed on the selected TRA;
the corrected image build, private MCP protocol checks and actual CloudCLI
package/service/provider functionality still need live acceptance.

## Install CloudCLI for the two selected accounts through the existing installer — 2026-11-09

Implementation `3d2309822815523ca746b05b20b9fa6c2fc4b29e`, deployment release
1.5.0, adds optional CloudCLI setup to the existing Claude/MCP installation job.
The operator selected the currently installed web account's release for both
accounts on new TRA deployments, while retaining existing production software.
Account names, exact version, private listeners, service lifecycle and environment
values belong to the selected instance's existing encrypted runtime namespace.
Native account, npm and systemd tasks supply the installation without another
Job Template, proxy, DNS route or credential type.

An optional captured Codex MCP connection keeps that account's original HTTPS
destination, bearer and approval setting together. It never substitutes the
current demo's AAP credentials or copies provider sign-in files. A short native
template supports absent or exactly matching managed TOML; a different file,
link or foreign-owned path is preserved and refused. Arbitrary TOML merging was
unnecessary for the controlled setup and would require a parser unavailable in
the declared collection version. Checksum, owner and mode readback verify the
managed file without a new parser, writer or dependency.

Nine native CloudCLI checks and nine existing runtime-loader checks passed,
including private service/environment rendering, account/input refusal,
standard-library TOML parsing in tests, repeat idempotence and preservation
failures. Syntax, compilation, whitespace and scoped strict lint checks passed.
The local collection/core compatibility warning was retained and reported.
These are source and local fixture results; execution in the declared EE,
new-account package/service deployment and authenticated browser/MCP/model
acceptance remain unverified. No production installation or private capture
changed during this preparation.

## Authenticate the private firewall dependency through existing runtime settings — 2026-11-09

Implementation `d83097a76496a840bee154e7a8b0f05b2d36de64`, release 1.4.1,
corrects the earlier assumption that the Hactar repository was public. The normal
monitoring job stopped at its unauthenticated checkout before firewall writes.
The existing Hactar reader can access the exact required commit; its token now
travels through the already approved selected-instance encrypted runtime file.
No credential type, service, stored Git authentication or secret transport is
added. The repository-scoped Git header exists only in the fetch process
environment; fixed source pins, TLS verification, redirect refusal, protected
logging and unconditional checkout cleanup remain.

Ten native firewall/authentication fixtures, eight runtime-loader checks, strict
production lint across eighteen discovered files and combined-playbook syntax
passed. A focused independent review found no significant issues. The tests
exercise actual Git header URL matching without network access and verify
literal private input handling, wrong/missing input refusal and no secret output.
They do not establish successful live retrieval, firewall application or the
complete monitoring/EDA restoration workflow; those remain acceptance work.

## Apply the selected monitoring grant through native Ansible — 2026-11-09

Implementation `5a3baad70dc01b6fa5d3942c6799579ac08d4508`, deployment release
1.4.0, completes the AIOps consumer of the approved Hactar firewall migration.
The normal Zabbix deployment no longer invokes the retired isolation helper.
It loads the immutable reviewed public Hactar tasks, asserts complete native
policy readback and verifies the selected hypervisor and saved guest identity.
Only the declared own-bridge TCP 443 grant is applied, using the certified
firewall role for ordinary runtime/permanent rules and native Hactar nft tasks
for early isolation. The approved temporary lock covers both layers and bounded
restoration; native service persistence checks and production exclusions remain.

The existing Machine and runtime Vault credentials are retained. All policy and
ownership inputs stay in the selected encrypted AIOps section; no custom host
JSON, new credential type, implicit Git publisher or additional job chain is
introduced. Fresh cloning still emits provenance without publishing a grant.
Fully unattended fresh-instance ownership publication remains a separate
factory decision; the consumer stops without a verified saved owner.

Eight focused native-Ansible orchestration fixtures and fifteen existing Zabbix
regressions passed. Strict production lint passed eighteen discovered Ansible
files; syntax checks resolved the actual installed certified role 1.120.5.
The reviewed functional files were preserved exactly while merging the published
MCP 1.3.1 diagnostics and RHSM work. These are local source/fixture results on
core 2.16.19 and Python 3.12.14, not live host application, vendor-role application
or a completed website outage/EDA restoration demonstration.

## Retain failed MCP build output privately — 2026-11-09

Implementation `6f3a297c9d7c106f9481765e2d74ffc0e5d39a4f`, deployment release
1.3.1, preserves evidence for an observed target-side container-build failure.
Protected task output and automatic checkout cleanup had left no retained
stdout/stderr from which to diagnose it. The actual build cause remains unknown.

Only the native Podman build task gains a standard Ansible rescue block. On
failure it writes the command's stdout and stderr to the selected runtime user's
server `logs/build.log`, with directory mode 0700 and file mode 0600, then fails.
Protected job logging and copy diff suppression remain enabled, and the existing
outer cleanup still removes temporary source files. Successful builds write no
diagnostic file. Existing server names select the Linux or Zabbix log location;
no JSON state, ownership marker, new helper, credential or job is introduced.

All four native build fixtures pass, including retained output and ownership,
private permissions, nonzero failure, cleanup, successful build and cache reuse.
Strict scoped lint, combined-playbook syntax and diff checks pass. These local
checks prove diagnostic retention; they do not prove a repaired live image build
or completed private MCP integration.

## Prepare RHEL subscription prerequisites before MCP builds — 2026-11-09

Implementation `d8bb6c25883cf1604849298afba0e2edcd065278`, deployment release
1.3.0, fixes the observed package-installation failure on the selected new TRA:
no RHEL repositories were enabled. Organization and activation keys belong only
to the selected instance's existing encrypted runtime settings. The standalone
Linux MCP job now loads that same protected document before preparing packages.

The certified RHEL System Roles collection is pinned to 1.120.5. Its complete
`rhc` entrypoint also changes Insights, while its bundled modules prohibit direct
use. The existing MCP path invokes only the shipped role initialization and
subscription task files. These task-file names are explicitly coupled to the
pinned version and must be reviewed on upgrade. Registration retains an existing
identity; repository enabling preserves unrelated repositories. No Insights,
remediation, forced re-registration, RPM transfer or additional job is added.

Three native subscription tests resolve the actual vendor task graph and check
selected input routing, existing-registration arguments and repository
preservation. Four target-build fixtures, eight runtime/Vault checks, strict
production lint and combined-playbook syntax pass. These local checks do not
establish live registration, container builds or end-to-end repair success.

## Build MCP images on the selected target — 2026-11-09

Implementation `7a973353e2c7e0215473b1d9393b5b984d54be57`, deployment release
1.2.0, implements this change. No live target-side build is claimed.
The owner selected building containers during
deployment rather than transferring image archives and RPM bundles through
the hypervisor. Both existing MCP playbooks now reuse exact public upstream
revisions and their unmodified native build recipes. Normal RHEL package
management installs the runtime, with signature checking retained.

Only a temporary public source checkout becomes the build context. Protected
instance settings and credentials remain separate and are configured after
building. The existing runtime account, rootless user mappings, local image
names, private stdio transport and read-only MCP checks are preserved. Standard
OCI source-revision labels allow a repeat run to reuse its image; no custom
build-state file, registry, helper or job template is added.

The existing certified Podman role has no public build interface, so the
bounded build operation uses native `podman build` through Ansible's argument
list command module. The obsolete custom offline-artifact validator is removed.
The private selected-instance configuration no longer needs image/RPM staging
metadata; other instances and runtime secrets are unchanged. A registry or
separate development/build host remains future work.

Four real-Ansible build-decision tests and ten existing guest/client/stdio
checks passed. Both entrypoints passed syntax checks; strict production lint
passed across seven discovered Ansible files. These checks use controlled local
fixtures, not real container builds or a completed end-to-end repair demo.

## Require actual website monitoring before enabling delivery — 2026-11-08

Implementation `f1b5d6421de10c3bb86358605f64e5eb72c592d2` adds two standard tasks to the existing monitoring
finalization: mark the readiness time, then wait through the existing private
`item.get` API for a normal HTTP 200 sample at or after that time. The sample
must pass before forwarding is enabled. The earlier configuration and frontend
checks did not establish that the monitoring guest could reach the website.
The real event test exposed that gap: a missing approved guest-to-host HTTPS
permission left the item unsupported and generated no event.

The new unsupported-sample execution test initially exposed another failure-path
issue: an explicit false failure expression could override retry exhaustion.
Both website and existing testserver health polls now retain standard URI and
bounded retry failure handling instead. Target identity, credentials, protected
logging and readiness predicates remain unchanged. No helper or publisher was
introduced; the exact host permission and aligned shared policy records remain
operator-prepared prerequisites.

All 15 existing and added versioned-monitoring tests passed in 187.499 seconds,
including healthy delivery, unsupported-sample refusal, quarantine, ownership,
protected inputs and repeated apply. Strict production lint, YAML/Python syntax
and whitespace checks passed. Changelog version 1.1.8 identifies this source
correction. Live HTTP sampling and event recovery remain unverified until the
pending firewall-record ownership decision permits the existing policy update.
The website was restored, its button disarmed and both activations disabled;
no model request or private MCP installation was performed.


## Bound monitoring DNS readiness through the observed negative cache — 2026-11-08

Implementation `93a30e36554c7e640ef2f711d00b6e1fc5d36d40` changes only the existing monitoring frontend's DNS
retry count from 30 to 65, retaining its ten-second retry delay and immediate
success when the original assertions pass. The controlled zone's SOA permits
600 seconds of negative caching; its provider and an independent public resolver
already returned the correct address while the hypervisor lookup still failed.
The previous 300-second window expired after the guest had been authenticated.

The selected IPv4, absent-IPv6, TLS, ownership and rollback checks remain
unchanged. No resolver fallback, fixed sleep, DNS record change, listener,
credential transfer or helper was added. The same deployment template reuses
its authenticated owned clone; VM ownership can be retained separately without
claiming its frontend is ready. All 14 existing versioned-Zabbix regressions,
strict production lint of the changed task file, YAML parsing and whitespace
checks passed. A normal AAP retry remains the live acceptance step; publication
alone does not prove the complete demo. The changelog identifies deployment
correction 1.1.7 and retains the unfinished 2.0 roadmap.


## Deploy Claude with the existing private MCP integrations — 2026-11-04

Implementation `80b7dff` adds one application playbook and its reviewed native
Claude release/ownership checks. The execution environment downloads the pinned
official binary with trusted HTTPS and validates its SHA-256 and size before
copying it to the verified TRA. The pin was checked against Anthropic's signed
manifest and published signing fingerprint. The actual incident-job account must
resolve the installed command and report the selected version. A different
existing command is preserved for review; no full Assistant Team installation
or new service, credential type or secret store is introduced.

The same job reuses the existing Linux and Zabbix MCP playbooks and their private
stdio/read-only verification. Their selected workspace now follows the incident
job's override consistently. Every existing directory component is checked
without following links before creation, existing directory modes are retained,
and the existing guardrails seed only a missing instruction file. User edits and
other MCP project entries remain intact.

The owner explicitly approved reusing the current Vertex authentication. Only
the selected project/region and approved authorized-user ADC are persisted in
the existing private runtime Vault and provisioned to that runtime account.
Conflicting provider/account configuration, unrelated paths and concurrent
authentication changes stop provisioning. Secret values remain literal and
protected. Provider recognition is checked without inference; private AAP MCP,
phase-output correction and functional agent remediation remain separate work.

Fourteen focused Claude/workspace/Vertex tests, ten MCP tests, seven native
runtime-loader tests and two private ciphertext-maintenance tests passed.
Native fixtures cover both modes, integrity failure cleanup, path/link refusal,
existing settings preservation, account conflicts, concurrent changes,
idempotence and literal secret canaries. Three playbook syntax checks and strict
production lint across ten files passed. Actual encrypted CaC renders eleven
templates in both modes with the existing credentials and opaque runtime input.
These results establish code/configuration readiness, not a live installation
or model test. The parent coordinates the shared target's normal deployment.

Integration `501821c` preserves the independently published visualization-link
documentation commits `c13573a` and `3eee49f` through a normal merge. Their source
and documentation remain intact.

## Require problem events before launching the agent — 2026-11-04

Implementation `ba7785d` requires the agent-unavailable name and problem value
before launching the existing remediation template. The selected live media
script was read back: it converts Zabbix macro strings to numeric event values.
Four focused tests execute the maintained JavaScript and evaluate the saved
condition with native Ansible. Problem values match; recovery, missing/unknown
values and unrelated event names do not. Offline production lint passed.
The website's separate problem/recovery rulebook remains unchanged.

Read-only inspection confirmed the existing template selects the verified TRA
and MCP account. Its private Linux and Zabbix stdio servers initialized and
listed tools without tool calls or image pulls. Concrete remaining prerequisites
are the Claude executable, target-owned provider authentication, reviewed
workspace instructions, private target AAP MCP configuration and a reviewed
provider-egress policy. No application job, activation, model invocation,
provider login or new fault was performed. Exact instance and inspection
metadata is retained in the private evidence Vault; the full agent-remediation
rehearsal remains unproved.

## Verify the published monitoring playbook through its normal job — 2026-11-04

Implementation `1172d8a`, published in revision `9b83204`, has now completed the
normal monitoring deployment using the matching private inputs from `f44193a`.
This verifies the repeatable playbook after the initial in-place API repair.
Independent readbacks found no remaining reconciliation changes, exactly the
selected forwarding action enabled, the website activation still running and
healthy content and arm endpoints over trusted HTTPS. Copied unrelated hosts
and actions remain disabled.

The public source, private capture and corresponding hypervisor policy changes
have been published and their remote heads independently checked. Exact job and
resource evidence remains encrypted in the private companion repository.
At that checkpoint, a separate AutoDeploy repeat-import failure was still under
investigation; it did not stop the working website activation. AutoDeploy
implementation `8c0af1c` subsequently preserved the original activation variable
text, and its normal import passed on version 0.34.3 while preserving activation
state, the Event Stream and existing template identities.

## Verify the existing agent job on its intended guest — 2026-11-04

The existing agent playbook completed a normal job after private capture
implementation `f44193a` selected this repository and host implementation
`223606d` recorded the approved HTTPS bootstrap allowance. Its fixed one-host
limit and guest machine identity were verified. Installation, selected server
configuration and enabled service passed, followed by a successful passive
agent ping from the matching monitoring VM.

The owner's real website button/webhook test also produced successful automatic
restore and rearm jobs. Exact environment/job details remain in the private
evidence Vault. Copied testserver monitoring and remaining guest recovery
restrictions are still separate unfinished work. These checks make no further
source-code or credential changes; Git publication remains pending.

## Reconcile copied monitoring before enabling delivery — 2026-11-04

Implementation `1172d8a` follows the owner's requirement to replace copied
production endpoints with the selected deployment's settings before enabling
event forwarding. It updates known host identities, item labels, trigger labels,
interfaces and URL macros in place, preserving record IDs and history. The
canonical website check stays distinct from the disabled imported duplicate.
Copied dashboard credentials are cleared, and stale administrator EDA media
associations are removed while unrelated media remain disabled.

The selected website action stays disabled through frontend and exact delivery
readbacks. The existing delivery flag enables only that action as the last
configuration write. Other inherited hosts and actions remain disabled. This
retains the approved quarantine and existing Basic Event Stream authentication.

Nineteen focused tests, including real Ansible execution of final enable and
failure-before-frontend paths, passed. Syntax, twelve-file production lint and
whitespace checks passed. The selected live clone's reconciliation readback is
idempotent, trusted frontend checks passed, and an unmatched diagnostic event
reached its own Event Stream over trusted HTTPS. A subsequent normal fault job
produced problem and recovery events; EDA automatically ran the existing restore
and rearm templates successfully. Final trusted HTTP checks confirmed healthy
content and an armed button, with the monitoring trigger recovered. Protected
evidence is retained in the private companion repository.

Publication remains pending under the active local-only Git rule. These live
settings were reconciled through the existing authenticated API using the
reviewed helper. The normal monitoring deployment job has not yet executed this
new, unpublished playbook revision.

## Verify the versioned website after base tooling — 2026-11-04

The normal website deployment from implementations `73d6b08` and `cf111b2`
has now succeeded after the owner-approved Git prerequisite installation.
Independent checks cover public trusted HTTPS, healthy content, valid nginx,
the selected new AAP webhook and enabled upstream certificate verification.
The matching monitoring item reports HTTP 200 and no problem trigger. The
button and event delivery remain disabled; no outage or agent execution was run.

The first certificate request saw cached NXDOMAIN after DNS creation. The
existing rollback preserved nginx; a normal rerun succeeded after independent
public A/AAAA convergence checks. This is an operational result, with no new
playbook, workflow, authentication mechanism or certificate-account registration.

## Verify both MCP jobs on the new TRA — 2026-11-03

The normal Zabbix MCP job and an independent stdio/read-only query now pass on
the fixes in `ef45ec7`, deployed at `15bf30e`. The exact approved image, private
API endpoint, 0600 configuration, read-only policy and existing Linux/client
settings were checked. Linux MCP was already independently verified on the
delegated-connection fix in `06f64ba`. Both actual deployment tasks are complete.
Website deployment and event/remediation readiness remain separate; no public
MCP listener or agent execution is introduced.

## Match the monitoring container user and native count response — 2026-11-03

Implementation `ef45ec7` fixes two observed failures in the real Zabbix MCP
deployment. The approved image runs as non-root UID/GID 999:999; its invocation
now maps the existing TRA user to those image IDs, preserving the owner's 0600
configuration and read-only mount. The server's unchanged safety disclaimer is
followed by a JSON string count, so the verifier decodes that exact payload
before requiring a numeric count. Authentication errors and malformed, empty,
object or list results still fail.

A native before/after test using the exact saved image reproduces the original
permission error and then completes stdio discovery and an authenticated
read-only query with unchanged private configuration. Ten MCP checks, syntax
and scoped production lint pass. Normal Job Template retry remains a separate
deployment verification. The website still requires its base tooling, and no
event delivery, outage, model invocation or public MCP endpoint is enabled.

The same publication documents independently verified Linux MCP and Zabbix
deployment results. The monitoring clone's identity and object IDs match its
private capture and source inventory; trusted public and guest-to-own-host HTTPS,
quarantine and the proxy backend pass. Website health and the full remediation
loop remain separate work.

## Wait for the protected monitoring frontend — 2026-11-03

Implementation `ef7af00` gives the final frontend probe a bounded retry window
after nginx publication. The expected result remains trusted HTTPS with HTTP
401 and a Basic authentication challenge, with redirects refused. Independent
checks passed after an actual deployment's final probe failed, so this change
handles temporary readiness failures without relaxing authentication or trust.

Native Ansible tests verify temporary failure followed by readiness, permanent
failure, and rejection of a missing Basic challenge. Scoped production lint
and the existing quarantine checks pass. Actual deployment retry is tracked
separately from this publication.

## Load per-instance application settings through native Vault — 2026-11-03

Implementation `ba099ef` implements the owner's approved whole-file settings
delivery in the existing private AIOps repository. The existing application
templates receive ordinary ciphertext strings. Native copy preserves that
ciphertext in a private execution-environment file; native `include_vars`
uses the already attached runtime Vault credential. A fixed schema checks
the selected instance and reviewed setting names before binding values, and
an `always` section removes the file after success or failure. Explicit
literal tags keep credential contents from becoming Jinja templates.

No custom decryption adapter, credential type, repository, service, dispatcher
or additional Job Template is introduced. A private maintenance command keeps
the existing CaC capture's opaque ciphertext equal to its encrypted runtime
file. Target-generated webhook and Event Stream settings still require the
initial CaC import; missing values stop dependent jobs before managed writes.
This replaces the earlier unsupported scalar-launch proposals documented above.

The private AIOps capture now owns selected guest and offline artifact data
instead of nested application settings on the AAP inventory host. Generic
source guest inventory ownership remains available for existing decommissioning.
The instance naming scheme is deliberately unchanged pending the user's
separate instruction to wait until the current import finishes.

Offline runtime preparation also imports only the reviewed, installed
release-owned vendor signing key after file hash and fingerprint checks. This
addresses an empty RPM key database in the upstream guest image while retaining
mandatory RPM signatures and package GPG checks; no external key is fetched.

Seven real-Ansible/schema runtime tests, two private maintenance checks and
eight MCP regressions pass. The actual private ciphertext loads in both Ansible
modes using ordinary JSON extra variables, with no secret output and cleanup
verified. Four application playbooks pass syntax; nineteen files pass scoped
production lint. Both-mode capture/dependency checks pass with all central
application fields removed from their fixture. No application, fault test or
activation is launched by this publication; a reference token remains only a
candidate until it authenticates on the verified new monitoring clone.

## Prepare target-local monitoring and the two requested MCP jobs — 2026-11-03

Implementation `fa73fef` adds the separately requested Zabbix deployment and
Linux/Zabbix MCP playbooks. All components reuse the selected AAP allocation;
verified guest artifacts and live machine identities prevent a production
destination fallback. Zabbix clones the saved image without altering it,
quarantines inherited integrations before starting monitoring, and retains
trusted public HTTPS with Basic authentication. Delivery is disabled by default.

Both MCP servers preserve their existing on-demand Podman/stdio transports on
the new TRA. They accept only verified local image archives and signed offline
runtime RPMs, use the existing guest account and direct guest-bridge SSH, and
perform read-only protocol checks. Linux MCP generates a private key on TRA
and installs only its public half on the new testserver. Zabbix MCP requires
the matching new private API and an explicit token. No public MCP listener,
Claude Code installation, model invocation or EDA activation is added. The
platform's separate private native MCP endpoint matches production; the owner
explicitly excluded public MCP exposure.

Website and frontend checks now respect the permitted DNS resolver and pinned
hypervisor route. Managed website monitoring requires explicit target-local
inputs instead of production defaults. Existing production lifecycle behavior
is preserved.

The runtime secret-input method remains an owner decision. Earlier proposed
inline Vault launch scalars were rejected by Controller, while JSON Vault
markers were accepted as ordinary dictionaries rather than decrypted values.
The documentation corrects that proposal. No replacement decoder, credential
type, store or input mechanism is implemented. Definitions can be imported
independently; missing required inputs stop secret-dependent jobs before
managed writes, and their saved defaults contain no secrets.

Twelve website tests, nine Zabbix tests and eight MCP tests pass. Six playbooks
pass syntax and twenty-one files pass production lint. The encrypted capture
renders against actual selected inventory data in both modes, and its ten
template references resolve against the new target's existing base credentials.
Publication launches no application, fault test or activation; actual runtime
proof remains open pending inputs and offline artifacts.

## Preserve the target-side content checkout across versioned deployment — 2026-11-03

Implementation `cf111b2` integrates the existing upstream content-checkout
behavior preserved by merge `d13f3e2`. The staged checkout is isolated per
allocation alongside its content and nginx paths. Managed recovery deployments
require the existing git package rather than installing it; legacy lifecycle
behavior is retained. The matching public AAP name is also checked against the
selected hypervisor's public IPv4 before its webhook is configured. All twelve
website tests, the browser lifecycle test and nine-file production lint pass
after integration. No live application job is launched by publication.

## Deploy the versioned website on its selected hypervisor — 2026-11-03

Implementation `73d6b08` extends the existing Enable playbook rather than
introducing another dispatcher or Job Template. The selected AAP allocation
determines both AAP and website public names. Strict hypervisor SSH pins and
machine identity are checked before remote changes. Per-version nginx, content
and cache paths allow separate deployments without overwriting unrelated sites.
DNS changes refuse conflicting addresses or IPv6 routes. Certificates use an
existing approved account, webroot renewal and trusted HTTPS; the nginx webhook
proxy also verifies the matching public AAP certificate.

The owner approved an initial configuration/website scope with monitoring,
shared fail2ban changes and button arming disabled until target-local monitoring
and repair are ready. EDA activation definitions remain disabled. Existing
production lifecycle defaults are retained. DNS and generated target webhook
inputs use a protected post-import launch handoff with the existing runtime
Vault, rather than a new credential type or store. An unattended combined
workflow is not implemented or claimed.

Nine focused tests cover identity/allocation rejection, DNS conflicts, nginx
rendering and the actual Ansible target checks; the three existing real-Ansible
hostname tests and browser lifecycle test pass. Nine-file production lint and
syntax pass. The actual encrypted companion capture renders and validates for
three allocation widths in both templating modes. Live deployment to the new
selected instance remains a separate verification step.

Historical entries below are reconstructed from the available Git history.
Reasons are documented in the cited commit messages, unless explicitly marked
as inference. History before the repository split is unavailable here and has
not been reconstructed. No environment credentials or addresses are recorded.

| Commit | Change and reason |
|---|---|
| `36ec974` | Established the clean, split repository for the monitoring → EDA → agent → AAP demo. Earlier history was retained in a private archive; the reasons for individual earlier decisions are unknown here. |
| `ce4eced` | Moved environment-specific configuration into inventory and sanitized documentation, so reusable content no longer embeds deployment details. |
| `00efe2c` | Added an audience button and a shell that polls separate page content. Moving that content produces a real outage while every open browser can observe recovery. |
| `05e0a12` | Added the corporate mockup, placeholder, and shared enable/disable playbook. Disabling keeps the URL usable instead of making the site appear broken between demos. |
| `8a48d73` | Removed external webfonts to avoid venue-network stalls. Also added a DNS publication playbook with an allowlist. |
| `8c6121e`, `dddbe6f`, `705c818` | Refined the button label and heading size/wrapping so the presentation remains readable across laptop and phone widths. |
| `b5cba5b` | Aligned fault injection, restoration, and lifecycle automation with the actual nginx host. Restoration also redeploys missing content when an aside copy is unavailable, and verifies HTTP recovery. |
| `89b3b4d` | Removed the generic DNS publication playbook at the user's request; it had no deployed template. |
| `67558a0` | Documented the need to separate fault injection from the remediation catalog. Catalog separation was deferred so the live demo could retain an obvious audience-facing template name. |
| `a8d6155` | Stopped the demo-specific fail2ban jail while enabled and restored it on disable, avoiding a room-wide ban when participants share an address. |
| `e4f914e` | Fixed jail restoration to use reload, since stopping removes the jail. Moved jail management after content tasks so failures cannot block teardown. |
| `a59887a` | Enlarged outage messaging for projector readability and corrected the displayed server signature. |
| `ec943aa` | Introduced server-owned arming and a fresh nonce per arming. All clients become disarmed after a press, recovery does not re-arm automatically, and distinct arming bodies avoid AAP webhook deduplication. |

## Current implementation

The lifecycle now disables site rate limiting during an enabled audience
session and restores the previous button limit on disable. Conference users
share a public IP, so per-IP throttling would otherwise reject legitimate
presses. Page loads and polling were already unrestricted. A dedicated
credential-free nginx include confines the change to this site's button
location; other virtual hosts retain their limits. Reload verification checks
new workers because this session found that nginx can reject a configuration
while the reload command still reports success.

Implementation commit: `798dc3d916c411bec405892cc2baa9c953454d26`.

## Rate-limit rendering correction

The first live Disable test rejected the generated nginx include because
escaped newline strings did not become directive separators in the controller
execution environment. The rollback restored the prior include. Literal YAML
newlines now separate directives, avoiding reliance on escape interpretation.

Fix commit: `be885755105dab94e9f4a4153f77ba1abfe6323a`.

The corrected live Disable → Enable → Disable sequence passed. nginx accepted
the include changes, the expected HTTP and arm-state checks passed, and the
demo-specific fail2ban jail was restored at the end. The site was left disabled.

## Monitored website repair routing

The website monitor needs to reach HTTPS on the web host from an internal VM.
The host's VM-facing firewall zone rejects that incoming connection even
though internet-facing HTTPS and outbound VM web access work. A source-restricted
TCP 443 rule admits only the monitoring VM. The user clarified that this is
static host networking setup, so the initial one-time AAP playbook and template
were removed; the address remains outside this repository. A separate EDA
rulebook routes the dedicated website-content problem event to the existing
deterministic restoration template.

Implementation commit: `1ead8a2`.

Static-firewall correction commit: `f0d3176`.

## Deferred token maintenance

The user asked to track rotation of all demo integration tokens for later
maintenance, without changing credentials during the current repair-flow
setup. This is recorded in the design backlog.

Backlog commit: `427a9a5`.

## Deferred job template catalog review

The user requested a later review of which templates the different demos
still need and consistent labels for easier browsing. No deployed template
was changed during the current repair-flow setup.

Backlog commit: `aab1238`.

## Rearm after monitoring confirms recovery

The audience should be able to repeat the fault-and-repair cycle without a
presenter running Enable between presses. Rearming immediately when the repair
job finishes could let a second press happen before Zabbix closes the first
problem, so that press would create no new problem event. The website rulebook
now distinguishes problem and recovery event values: the former restores
content, while the latter launches the existing arm playbook through a job
template. A separate action scoped to the website trigger sends recovery
events to the same Event Stream. The arm playbook checks the content endpoint
before issuing a fresh nonce.

Implementation commit: `044bd41`.

## Compare numeric Zabbix event values

Live EDA logs showed that comparing a numeric event value with a quoted string
prevented both website rules from firing. Numeric comparisons restored problem
handling. Recovery delivery also required extending the existing Zabbix media
script's problem-only guard to accept recovery, while preserving the established
Event Stream destination, authentication header, and payload handling.

Rulebook fix commit: `fc075c7`.

## Tie monitoring to the website lifecycle

Disable now pauses the dedicated trigger and item before removing content.
Enable waits for a fresh healthy sample before enabling the trigger and arming
the audience button. This prevents intentional shutdown from starting a repair
and prevents audience presses before monitoring is ready. Live lifecycle jobs
1550 and 1552 verified the execution environment's API access and Vault setup.

At the user's request, encrypted project-root `myvars` supplies the monitoring
settings using the existing Vault credential. A standalone project checkout
cannot read the parent repository's shared Vault. The project file contains
only its monitoring settings. Vault-structure cleanup, token rotation, and
template catalog review are deferred until after the conference.

Implementation and integration-documentation commit: `b20aaa9`.

## Share concurrent audience deliveries at nginx

Ten simultaneous requests with the same arming nonce created nine fault jobs
despite AAP's sequential deduplication. Queued duplicates could outlive the
outage and inject another fault after recovery, so six queued test jobs were
cancelled. A dedicated nginx POST cache and cache lock now share one accepted
upstream delivery for each request body. Each automatic rearm produces a new
nonce and cache key. Two subsequent ten-request rounds each created exactly
one successful fault job, repair job, and rearm job.

The nginx snippets are versioned without private vhost headers. Live deployment
preserved existing access restrictions and forwarding, used a private backup,
validated nginx, and verified worker replacement. The browser now treats a 423
race as another participant pressing first and displays an automatic-recovery
message. A test of the actual page script verifies repeated transitions and
nonce changes without a page refresh. The recreation guide records today's
setup, troubleshooting, and validation, with environment-specific values kept
in encrypted configuration.

Implementation commit: `b49a988`.

## Final conference reliability rehearsal

The deployed lifecycle and concurrency fixes passed Disable 1581, Enable 1583,
two ten-request automatic rounds (1585/1587/1589 and 1591/1593/1595), and final
Disable 1597. Each round created one fault, repair, and recovery-driven rearm
job. Twenty simultaneous-round requests returned 202; late presses returned
the expected 423. Zabbix sent both event types without error and EDA logs
confirmed the repair and arm launches. The final placeholder, disarmed panic
endpoint, disabled monitoring, restored limit, and restored jail were verified.

The recreation guide includes the integration patches, protected Vault setup,
source-controlled cache snippets, a generic vhost example, operational lessons,
and test evidence. Optional improvements remain deferred after the conference.
Validated implementation commits: `fc075c7`, `b20aaa9`, and `b49a988`.

## Make the outage message visible to the audience

At the user's request, the technical missing-file sentence was replaced with
"OMG, PANIC, it is KAPUTT!!!" in larger bold letters. The detection timestamp
is retained, and reduced vertical padding leaves room for the larger message.
This is a presentation change; the user explicitly requested no repeated
end-to-end rehearsal. Deployment uses the existing Enable template.

Enable job 1616 deployed the change successfully from revision `ce0b102`.

Implementation commit: `1e7bcfd`.

## Shorten website monitoring to four seconds

The user requested faster website checks after the twenty-second rehearsal.
The dedicated HTTP agent item's interval was changed through the Zabbix API to
`4s`, retaining its enabled status. Readback confirmed the setting, and five
recent HTTP 200 samples were recorded four seconds apart. The recreation guide
and README now specify the new interval; earlier rehearsal results remain
historical evidence of the twenty-second configuration.

Configuration documentation commit: `4b447fd`.

## Make website health visible throughout the demo

The user needed a persistent green → red → green indicator. Short outages
were detected and repaired in twelve seconds, while a thirty-second frontend
refresh could miss the problem and show only the recovered record. A private
native Zabbix map now links one trigger element to green healthy, red problem,
and grey disabled icons. The presenter's profile refresh was changed to four
seconds. Standard dashboard widgets have a ten-second minimum refresh, so
the standalone map is the presentation view.

The existing website host's visible name was changed to its website hostname
for easier discovery under Monitoring → Hosts. Its technical identity and
HTTP check were retained. Map bindings, ownership, and profile refresh were
verified through API readback. The user confirmed the live-map icons looked
good. The repository includes the PNGs, matching SVGs, a standard-library
generator, and a generic map-create template with recreation instructions.
The generator and JSON template validation completed successfully.

Configuration documentation and asset commit: `964f666`.

## Rename the audience outage job template

At the user's request, the fault template is now named Simulate Website
Outage, with Inject Website Fault as its exact description. Only its name
and description were changed through the controller API. Readback confirmed
the rename and retained template ID, playbook path, webhook service, and
execution settings. The button's webhook references the ID, and the EDA
rulebook names only the repair and arm templates, so no nginx or rulebook
change was required. Current documentation and backlog references use the
new name; the original playbook filename is retained.

Configuration documentation commit: `964f666`.

## Refresh the EDA delivery display automatically

The user confirmed that filtering Reports → Action log made new deliveries
easier to identify, but that the report did not refresh automatically. A
private presenter dashboard now uses a native Action log widget with a
supported ten-second refresh, five newest-first entries, and a rolling
five-minute window. Its filters follow the existing problem and recovery
actions and Event-Driven Ansible media type. This retains pending and failed
notifications as well as successful deliveries. The problem action remains
shared, so other demo incidents can also appear in this view.

The standalone health map keeps its four-second profile refresh. The delivery
widget has its own refresh setting, and recent notification records remain
visible after the website has recovered. API readback verified private
ownership, no sharing entries, and every saved widget field. Browser refresh
behavior was not independently observed during creation. A portable request
template and the README/recreation guide record how to rebuild the dashboard.

Configuration documentation and dashboard-template commit: `8179c7a`.

## Combine website health and event deliveries

The user requested the existing green/red health indicator on the custom
delivery dashboard. A native Map widget now shows the existing live website
map on the left, with the Action log on the right. It reuses the map, trigger,
and icons. The existing log widget, its filters, and the dashboard's private
ownership and sharing were retained.

Both widgets use the supported ten-second dashboard refresh. The standalone
map remains available with four-second profile refresh for faster health
updates. API readback verified both map and log bindings, the side-by-side
geometry, widget refresh settings, and preserved access settings. The portable
dashboard template and recreation instructions now include both widgets.

Configuration documentation and dashboard-template commit: `e00f8a0`.

## Preserve the unfinished AAP dashboard extension for another session

The user requested the selected EDA Event Stream's received count and recent
and currently running Big Bad Button jobs on the existing Zabbix dashboard.
The job queries are restricted to the demo templates. A gateway read-scope
token supplies API access; environment values remain in the project Vault,
the Zabbix token macro is secret, and preprocessing retains only the fields
needed for the display. Existing service health and notification widgets are
retained in the expanded six-widget layout.

The configuration was created and read back during the earlier session, but
metric collection failed because the Zabbix poller could not validate the AAP
certificate issuer. The issuing CA needs to be checked and trusted on the
poller; TLS verification remains enabled. This is an unfinished checkpoint,
not a claim that the new dashboard works end to end. Local preprocessing,
syntax, template/layout, documentation-link and Vault checks passed.

The user cancelled the extra ten-second repair pause after confirming that
the existing job works well live. The uncommitted pause was removed before
deployment; the repair playbook is unchanged. On 2026-10-17 the user requested
a committed handoff so another chat can resume from Git and the existing
Vault password file. The README, recreation guide, backlog and dated handoff
record the scope, blocker, external access prerequisites and remaining checks.
Generated Python bytecode is excluded from version control.

Checkpoint implementation and handoff commit: `f03a18f`.

## Select the website hostname per environment

The hypervisor rebuild needs production and test copies to run separately.
The enable/disable, content-restore and button-rearm checks now use an
environment hostname instead of a literal production name. The existing
production value is preserved in the encrypted project Vault; inventory or
job extra variables can override it. HTTPS verification, loopback resolution,
expected status codes and all other lifecycle tasks are retained.

Restore and rearm now load the same Vault file as enable/disable. Their
existing machine-only templates must receive the existing project Vault
credential before this revision is synced into a deployed controller. This
requirement is recorded in the README and recreation guide. No controller
settings, project syncs or live website changes were made for this change.

Three local Ansible tests use synthetic encrypted settings and a curl recorder
to cover the production default, an inventory-selected test hostname and a
job override. They exercise argument rendering without contacting services.
Syntax and lint pass. Comparison with the preceding revision confirms the
other tasks and existing Vault settings are unchanged; a live lifecycle
rehearsal remains part of replacement-host validation.

Implementation and documentation commit: `89e113f`.

## Prepare the hostname revision for main — 2026-10-30

The user prefers working on main and explicitly approved attaching the
existing project Vault credential to the restore and rearm templates before
merging the hostname change. Both associations were applied through the
controller API and verified by readback, preserving their machine credentials.
The MCP credential-association tool's request schema could not express an
existing credential association, so the normal authenticated API was used
with TLS verification. No credential was created and no lifecycle job was launched.

The generic recreation instructions continue to require Vault on all four
lifecycle templates. The current deployment's association is complete;
cloned-controller setup and a live recovery rehearsal remain separate work.
The source implementation remains `89e113f`, with its production hostname
default encrypted and inventory/job overrides covered by three local tests.


## Validate the offline runtime install set on the selected guest

The existing runtime installer from f8ccebe keeps signature and repository
restrictions. Private configuration implementation 04267b8 corrects its RPM
input after DNF rejected an overbroad dependency request before installation.
The revised procedure resolves the runtime against the selected guest package
database, includes conditional SELinux providers, and records only the proven
install set. The real read-only solve required no installed package removals.
This documentation does not claim the later installation or MCP smoke test.


## Preserve original SSH context and complete cloned guest identity

Implementation 06f64ba fixes delegated testserver connection options by reading
the original TRA facts explicitly. The actual MCP installation reached the
identity check after installing the verified runtime and image, then Ansible
failed to resolve the delegated variables before SSH. A native SSH recorder
reproduces the original error and verifies the corrected pinned connection.

The Zabbix deployment also emits complete verified machine, SSH and network
ownership once guest identity has been checked, supporting later MCP setup and
cleanup. Its exact-disk guard accepts the positive numeric index produced by
libvirt while rejecting foreign source attributes and different files. Nine MCP
cases and nine Zabbix cases, syntax checks and scoped production lint passed.
These fixes do not claim the subsequent live deployment has completed.


## Keep the cloned Zabbix hostname canonical

Implementation eac43d7 places the clone hostname first in the one owned hosts
entry for versioned proxy URLs and idempotently repairs that same entry on an
existing clone. The actual guest had the correct static hostname and verified
machine identity, but its fully qualified hostname resolved to the first website
alias sharing that address. The existing identity check now retains its purpose
without replacing unrelated hosts entries or recreating the VM.

Nine focused cases, native old-entry repair and unrelated-localhost preservation
checks, syntax and scoped production lint passed. The server remained masked
during diagnosis; no source monitoring service or credential was changed.

## Visualize missing-agent recovery through the existing AAP catalog

The user requested one continuous missing-`zabbix-agent2` recovery story with
**AAP as the Trusted Execution Layer**, using the Windows + AAP visualization
as the presentation reference. Release 1.1.0 adds a buildless static frontend
in `demo/` with an explicit SVG platform containing EDA, separate MCP interfaces,
and 17 presenter-paced stops. AI investigation, evidence correlation, catalog
discovery, job requests, AAP execution, and monitoring confirmation remain
distinct. A successful remediation job leaves monitoring unresolved until a
subsequent check confirms recovery. The functionality-demo wording separates
platform capabilities from configured controls and agent instructions.

The repository had no configured Pages site or workflow when inspected. The
new workflow follows the reference's GitHub Actions approach and stages only
an explicit frontend allowlist. This avoids uploading automation or protected
configuration alongside the walkthrough and needs no frontend build dependency.
This work changes no live AAP, monitoring, managed-host, or agent configuration.

Validation: both runtime scripts passed syntax checks; 14 built-in Node tests
passed for story ordering, MCP routes, AAP-originated execution, monitoring
verification, and actual application handlers in a minimal DOM harness. HTML
references, relative links, workflow structure, local assets, and sensitive
patterns were checked. The user declined Chromium installation; no browser was
installed and rendered desktop/mobile inspection was not performed. The DOM
harness does not attest to browser layout.

Implementation commit: `19da250`.

Publication outcome: the user explicitly requested pushing the visualization
and its GitHub Pages link. Both implementation and decision commits were pushed
to `main` over SSH. The first workflow run failed at Configure GitHub Pages
because Pages was not enabled. After inspecting that exact error, Pages was
enabled with the workflow build source and only the failed deployment was
rerun. GitHub Actions run `41824037505`, attempt 2, succeeded at source
`777ec46`; both validation and publication succeeded. The public HTML returned
HTTP 200 and matched the committed frontend byte for byte. No Chromium was
installed, no browser-based layout review was claimed, and no managed
infrastructure was contacted. Implementation remains `19da250`.

## Separate AAP brand color from incident status

The user requested a more professional, fresh technical palette, proposed
Red Hat red for AAP, and approved the resulting color set. Release 1.1.1 uses
the official `#ee0000` as a fixed AAP header and headline accent above a dark
navy platform. This preserves clear Red Hat identity while keeping brand
color independent of incident state. White surfaces, blue interactions and
MCP reads, and teal AI/execution accents replace the softer mixed palette.
Dark crimson Problem statuses and green Recovered statuses retain the agreed
monitoring story. Labels, line widths, and dash patterns continue to carry
meaning alongside color. This is a demo palette, not a claim of full Red Hat
product-interface compliance. The brand reference is
https://www.redhat.com/en/about/brand/standards/color.

SVG marker colors match their paths and legend. Muted text is darker for
readability, and twelve representative text/background combinations meet
4.5:1 contrast or better; the white AAP heading on brand red measures 4.53:1.
All 14 existing story and application-handler checks passed, both runtime
scripts passed syntax checks, and a structure comparison confirmed the CSS
changes affect color rather than layout or behavior. No new tests were
added for this visual correction. No browser was installed or run, in line
with the user's server constraint; rendered review remains unverified.

Implementation commit: `fdd676f`.

## Reduce the visual dominance of the AAP brand accent

After seeing release 1.1.1 live, the user found the solid Red Hat red header
visually harsh. Release 1.1.2 restores the deep navy AAP header and dark
headline, retaining only a thin red brand line and small brand details.
The blue MCP paths, teal AI and execution accents, and labeled crimson/green
incident states remain. This makes the large architectural form calm and
stable while keeping a small brand reference.

Both runtime syntax checks and all 14 existing story/application-handler tests
passed. This correction changes color emphasis only and adds no browser or
new dependency. Rendered browser inspection remains unverified under the
user's no-Chromium constraint.

Implementation commit: `06a06b9`.

## Show an interchangeable AI agent role in the walkthrough

The user requested replacing the displayed Claude Code CLI label with
**Codex/Claude/Copilot etc**. Release 1.1.3 shows that exact text on two lines
inside the existing agent node and uses generic runtime wording in the
walkthrough. The surrounding architecture, MCP paths and AAP execution
relationship are retained. Technical detail explicitly states that the current
repository launcher invokes Claude Code CLI and preserves its real source
excerpt and job-template names; this presentation change does not implement
additional runtime integrations or alter automation configuration.

Validation: both runtime scripts passed syntax checks, all 14 existing model
and application-handler tests passed, the SVG label's combined text matched
the request exactly, and diff checks passed. Automation, agent instructions,
and rulebooks were verified unchanged. No dependency or browser was installed
or run; rendered layout review remains unverified.

Implementation commit: `26223e3`.

## Make functionality more prominent than product names

The user clarified that functionality should be the primary visual message.
Release 1.1.4 makes PROD SERVER, MONITORING, and AGENTIC AI the large headings,
with smaller captions reading Red Hat Enterprise Linux, Zabbix in this case,
and Claude in this case. Role headings use 22 px SVG type and product captions
11 px. The AAP platform follows the same hierarchy: TRUSTED EXECUTION LAYER
is the 25 px heading and Ansible Automation Platform is the 12 px product
caption. Existing palette, shapes, connection routes, step controls and
monitoring-verification behavior remain. Other agent runtimes are still
mentioned as examples in technical documentation; no runtime configuration
was changed.

Validation: both runtime syntax checks, all 14 existing story/application
checks, exact heading/product-caption verification, and diff checks passed.
Automation, rulebooks, and agent instructions were verified unchanged. No
new tests were added for this presentation adjustment. No browser or dependency
was installed or run; rendered browser review remains unverified.

Implementation commit: `b7c1409`.

## Introduce the incident with a general error heading

The user requested replacing One package disappears with An error suddenly
arises. Release 1.1.5 updates the failure-step heading and initial Next-button
label, reusing the existing arrow. The underlying missing-agent-package
scenario, explanation, technical detail, and state transitions remain.
Both runtime syntax checks, all 14 existing tests, and diff checks passed.
No browser, dependency, or runtime configuration changes were needed.

Implementation commit: `39c4e60`.

## Give Ansible Automation Platform the leading product identity

The user explicitly requested a much larger, bold Ansible Automation Platform
name because AAP is the central character. Release 1.1.6 gives the full product
name 32 px SVG type at weight 750, alongside a 20 px Trusted Execution Layer
label. The product title is bounded to 430 SVG units to preserve clearance
for the existing job-dispatch and MCP paths. Other components retain their
large function headings and small product captions. Palette and workflow
behavior remain unchanged.

Both runtime syntax checks, all 14 existing tests and diff checks passed.
Automation, rulebooks and agent instructions were verified unchanged. No new
tests were added for this presentation change; no browser or dependency was
installed or run. Rendered browser review remains unverified.

Implementation commit: `bf52f59`.


## Enable verified Linux monitoring through the existing deployment

The copied monitoring image carried Apache checks that do not apply to the
minimal versioned testserver. Agent installation alone also left that host
disabled. The existing Zabbix deployment now accepts an explicit per-instance
monitoring opt-in after agent readiness. It verifies the actual domain/lease and
passive agent identity, enables reviewed Linux/ICMP checks, disables only the
retained Apache entities and requires fresh numeric samples. Unknown template
ownership fails before status changes. Existing records/history, website
forwarding and the disabled general Claude activation are preserved; no model
invocation or new job/service/credential is introduced.

Implementation: `a2ccdd9`. Integration `e688f67` preserves the independently
published interactive walkthrough. Native fixture execution covers normal
deployment and repeat configuration; identity, ownership and stale-sample
regressions, syntax and scoped production lint passed. Both the normal monitoring deployment and an unchanged normal repeat passed
actual fresh-sample and independent configuration readbacks. Original check IDs,
website readiness and the disabled general Claude activation were preserved;
exact runtime evidence remains in the private companion Vault.


## Keep application identity stable when the AAP inventory name changes

The launch input selects the current AAP inventory entry. Private AIOps guest
and runtime records use that entry's existing `vm_resource.vm_name`, retaining
the created VM name independently of its inventory alias. Placement and FQDN
lookups continue to use the selected entry. This permits inventory naming
cleanup without renaming VMs, tokens, registry records or runtime Vault keys,
and requires no new mapping or store. Missing VM metadata stops rendering.

Companion implementation: `a9ed0be`. Full resource rendering is identical for
the original selection and renamed alias in both native Ansible modes, including
runtime ciphertext, guest identities and monitoring opt-in. Current monitoring
and activation readbacks remain healthy; no application job was launched.

## Make the published visualization easy to find in the documentation

The user requested adding the visualization link to the AIOps demo repository's
documentation. The link already appeared in the walkthrough section; this
change adds a prominent link directly beneath the title of the repository
README, starting-setup guide, and presenter guide. Readers can open the static
recovery story before following the implementation documentation. Existing
concurrent documentation and automation updates were preserved by first
fast-forwarding the clean checkout to current main over SSH.

Validation checked the exact destination at all three entry points and clean
diffs. This is documentation only: frontend version 1.1.6 and all runtime,
workflow, configuration and dependency files are unchanged.

Implementation commit: `c13573a`.

## Bound the existing agent repair and trust only the selected private AAP

Implementation `8422662` carries the selected private AAP MCP connection through
the existing encrypted runtime and installer. Application-scoped verified CA
trust leaves system trust unchanged, preserves unrelated Claude settings, and
does not publish an MCP endpoint. The existing runner keeps native permission
checks and uses a small deny-only invocation hook for the verified repair
template and Linux host. It reports success only after actual repair children,
the selected agent service and fresh monitoring recovery pass independent checks.
The existing agent installer now verifies packages using the fingerprint-pinned
official signing key.

Native HTTP and certified Controller modules cover network probes and child-job
verification. Remaining protocol/selected-data filters and the invocation hook
have explicit boundaries; broader standard-content cleanup is separate work.
Twenty focused tests, syntax checks and compilation passed, including failed
child, stale monitoring, wrong CA, target/override refusal and preservation of
edited instructions. Optional lint was not verified. These checks do not claim
a completed live remediation rehearsal.

Before publication, the owner approved pinning only the original production
SCM Project to tested commit `b32ceb675d2699205400daee327f9b89ddb5f10a` because
its legacy runner lacks the new encrypted runtime inputs. API readback and the
automatic SCM update confirmed that pin; production execution was unchanged.
Shared desired CaC remains on `main` for test and future instances. Removing
the production exception requires an explicit runtime migration. No new
credential type, store, repository, Job Template, public listener or service was
introduced, and no model call, fault or activation was started by publication.

## Forward only selected agent incidents and require a real repair — 2026-11-06

Implementation `c618d1f` adds one allocation-local Zabbix action for the verified
testserver's existing agent-availability trigger. It reuses the current Event
Stream media and recipient, and resolves the trigger only after copied monitoring
has been reconciled. Both selected actions remain disabled until final delivery
validation; the existing delivery setting can then enable them. Imported
unfiltered actions and media remain disabled, and no EDA activation is enabled.

The bounded runner now requires at least one native repair child before accepting
recovery. Existing target checks, child success, service and fresh monitoring
proof remain in place. The manual guide now describes the maintained native
permissions and bounded job rather than duplicating an obsolete bypass command.
Active MCP, EDA and walkthrough guides link to that procedure as well; archived
historical notes retain their original context.
The runner's non-idempotent invocation is reported as changed, and its long
expressions were wrapped for the existing production lint profile.

Focused native checks reject an absent or failed repair, stale monitoring and
untrusted TLS; selected-action checks preserve imported restrictions. Both
playbooks passed syntax and thirteen files passed offline production lint.
Code readiness is separate from normal monitoring setup and the controlled
alert-to-repair test, which remain pending at this publication checkpoint.

## Read project identity from the actual Controller job — 2026-11-06

Implementation `269a2e7` fixes the first live event-driven runner attempt, which
stopped before model invocation because Controller does not inject a project-ID
variable. The runner now uses the existing certified Controller job-list module
to read its native job ID through selected trusted HTTPS. It verifies the
injected inventory and exact saved limit, then uses that native project ID for
repair selection and child verification. No target restriction was removed.

The real monitoring event reached the Event Stream, the intended EDA rule and
the saved runner. After the pre-model failure, the agent activation was stopped
and the existing repair restored the service; fresh monitoring confirmed recovery
of the original problem. The model repair remains unverified and needs a new
controlled test. The existing native fixture now covers a Controller context
without a synthetic project variable and rejects a mismatched current-job
inventory. Syntax checks and focused offline production lint passed.

## Match the installer's default workspace — 2026-11-06

Implementation `d81e7e6` fixes the next live attempt. The event reached the saved
runner and passed its initial context
check, but stopped before model invocation because an absent workspace override
was supplied as null. The existing workspace filter expects an empty string to
select the installer's account-local default. The correction uses that same
default without changing installed files or allowing a different destination.

The existing native argument fixture now evaluates the actual default-workspace
expression under both supported Jinja modes. Read-only checks against the selected
installed user, instructions, application CA and private MCP definitions passed.
The activation was stopped and the normal repair succeeded after the failed
attempt. No model inference ran; full automatic remediation remains unproved.

Implementation `54304f1` extends only the existing monitoring postcheck from
ninety seconds to three minutes. The controlled cleanup exposed a real
107-second delay between a successful repair and original-trigger recovery,
followed by a fresh agent item sample. This accommodates the existing passive
availability/item polling without weakening service, child-job, target or TLS
checks. The model's 600-second hard timeout and maximum repair count are unchanged.

## Keep useful failure metadata without exposing model output — 2026-11-06

The first real bounded model invocation launched the correct existing repair,
which succeeded. Independent checks confirmed the selected service and fresh
monitoring recovered. The parent runner nevertheless exited unsuccessfully
inside its CLI command before its acceptance checks. Protected command output
was censored and no persistent session/debug log was available, so the exact CLI
cause remains unknown; successful remediation acceptance is not claimed.

Implementation `671b4a8` adds only numeric CLI exit code and an explicit whitelist
of known completion markers to the existing failure message. Raw model/tool
output and stderr remain protected. This does not recover discarded output from
the prior attempt or change its model budget, permissions or cleanup. The
existing native fixture verifies recognized diagnostics are visible and secrets
in stdout, stderr and unrecognized status values stay absent. Focused tests,
syntax and strict offline production lint passed. A further controlled model
attempt remains a separately reviewed action.

## Allow the observed investigation to finish within the same timeout — 2026-11-06

Implementation `67a6e69` raises only the existing invocation turn limit from
24 to 48. A reviewed diagnostic episode exposed CLI exit code one and
`error_max_turns` after the selected native repair succeeded. Independent
service, fresh item and original-trigger recovery were verified, and the
activation was stopped before any further inference.

The existing 600-second hard timeout, at most two repair children, selected
target, prompts, deny hook and TLS checks are unchanged. The actual argument
fixture now asserts both 48 turns and the unchanged timeout. Focused native
tests, syntax and strict offline production lint passed. This publication does
not claim that a subsequent full remediation acceptance has passed; its live
test requires the separately reviewed finite window.

## Verify the complete controlled agent-remediation chain — 2026-11-06

The reviewed runtime at `3da21af`, including bounded-turn implementation
`67a6e69`, passed the real isolated service-outage rehearsal. One operator stop
on the identity-pinned selected guest produced a new agent problem, reached the
current Event Stream and intended EDA rule, and launched one native runner.
The single model invocation launched one saved repair, which succeeded. The
runner independently verified the child target, active service, fresh agent
sample and original-trigger recovery before reporting success.

The reviewed scoped agent activation remains enabled after success, alongside
the unchanged website activation; imported unfiltered forwarding stays disabled.
This matches the existing captured desired state without adding an autostart
framework. The generic importer still preserves existing activation runtime and
requires the explicit reviewed enable step for a fresh definition. The shared
writer window was released immediately after the actual success/proof.

The test exercised a stopped service rather than package removal. It establishes
this controlled demo flow, not a production migration, unrestricted remediation
catalogue or completed formal code review. The production tested-commit pin was
not changed.

## Fit the architecture to the viewport and lighten AAP

The user reported the bottom AAP platform extending below the screen and
requested a lighter appearance. Release 1.6.4 places the explanation and
navigation above the workflow in the left column on wide laptop/desktop
viewports. The right architecture panel fits its SVG to available height
while retaining aspect ratio. Supporting evidence moves into the existing
Technical detail dialog. Narrow or short windows retain natural page scrolling.
The fitted arrangement applies at 1100 CSS pixels wide and 650 high or greater.

AAP retains its large bold name and structured platform form with a slate-blue
header, pale blue body, light internal panels and navy text. Active flow paths
use a crisp light casing where they cross the header. An independently reviewed
sizing chain and named explanation scroll region address layout/accessibility
concerns without adding a frontend framework or changing the recovery story.

The user explicitly requested pushing the prepared fix without adding the
proposed GitHub browser-test job for now. Both runtime syntax checks, all 14
existing model/application-handler tests, HTML IDs/ARIA checks, six key text
contrast checks (minimum 5.40:1) and diff checks passed. Rendered screen fit
and real-browser accessibility remain unverified; source checks are not
presented as browser proof. No browser, dependency, CI or infrastructure
configuration change was made. An isolated checkout preserves unrelated
unpublished deployment commits in the original checkout.

Implementation commit: `d8e6680`.


## Keep Next beside the motion control

After manually checking release 1.6.4, the user reported improved screen fit
and requested Next on the right immediately to the left of Motion on/off.
Release 1.6.5 moves the existing Previous/Next controls into the architecture
header, directly before Motion, preserving the fitted diagram and lighter AAP
palette. The header wraps above the controls on narrow screens, long Next
labels wrap within their button, and primary controls precede the workflow
list in keyboard order. Explicit desktop grid placement preserves the columns.

Both runtime syntax checks, all 14 existing story/handler tests and diff checks
passed. Source review covered header sizing, label wrapping and keyboard order;
HTML IDs, ARIA references and control order were checked. No browser was
installed or run, and rendered layout remains unverified. No CI job, dependency,
automation runtime or infrastructure configuration changed.

Implementation commit: `5232ee3`.


## Highlight rule matching and AI correlation

The user found that the status-only Rule condition matched and Correlating
three sources moments did not draw the audience's attention. Release 1.6.6
adds a teal status band, bold label and stronger component outline at those
two steps. One 0.9-second border emphasis settles into a persistent cue for
presenter pauses. Leaving the step clears its cue; returning replays the
emphasis. Existing Motion off and reduced-motion defaults suppress animation
while preserving the static cue.

The implementation uses existing step state with SVG/CSS only; runtime
JavaScript, navigation placement, layout, recovery story and dependencies are
unchanged. Independent source review checked geometry, CSS specificity and
motion handling, and led to a shorter AI status band to clear the footnote.
Both runtime syntax checks, all 14 existing story/handler tests, HTML/ARIA and
diff checks passed. Status text contrast is 6.27:1, band border 3.27:1, and
component border 4.64:1. Browser rendering, animation and exact glyph fit remain
unverified; no browser installation or additional CI job was performed.

Implementation commit: `b96abc8`.


## Quiet the central AI agent with slate grey

The user found the central green AI card too visually dominant and approved
a cool slate-grey background, border/constellation and dark slate text, with
muted steel-blue emphasis during reasoning. Release 1.6.7 applies that palette
to the AI card, softer halo, constellation, status band, finite animations and
reasoning strip. The old green gradient is removed. EDA rule matching and AAP
execution retain their existing teal styling; layout, navigation and story
remain unchanged.

Independent source review checked idle/active/reasoning overrides and shared
highlight/animation coupling, confirming no visible AI green leak. The soft
approved decorative border is intentionally less prominent; primary text
contrast is 9.20:1, secondary text 5.54:1, and highlighted status text 8.13:1.
Active status/reasoning borders reach 3.74:1 and 3.99:1. Both runtime syntax
checks, all 14 existing story/handler tests, HTML/ARIA and diff checks passed.
Motion off still suppresses finite animations. No browser was installed or
run, so rendered colour balance remains unverified. No dependency, CI or
infrastructure change was made.

Implementation commit: `d8758f1`.


## Let uploaded Pages artifact metadata settle

Two fresh 1.6.7 publication runs uploaded the frontend successfully but the
immediately following deploy-pages action found zero artifacts; later API reads
found the valid uploads. An in-place publication-job rerun also reproduced the
known duplicate-name failure after reupload. No successful deployment was
claimed from these attempts.

Release 1.6.8 retains the approved slate-grey AI palette and adds a single
five-second pause after upload in the existing publish job. This is a small
mitigation for the observed metadata visibility delay, not a readiness guarantee.
No new job, dependency, action upgrade, permission, staging rule or failure-masking
path was added. Source review and YAML checks confirmed those boundaries; actual
publication remains the decisive check. The workflow comment links to the Pages
troubleshooting guidance. Use a fresh workflow run after duplicate uploads rather
than rerunning a job that uploads the same artifact name again.

Implementation commit: `150dcc4`.


## Add a parallel projector presentation design

The user requested a second design for the same content, with an immediate
Enable presentation mode / Exit presentation mode switch, and explicitly asked
to apply the researched presentation guidance. Release 1.7.0 adds a wider,
simpler SVG drawing and scoped projector styling, driven by the same existing
17-step scenario and application state. Switching keeps the current step, URL
fragment, job/monitoring state and motion choice. Restart keeps the selected
view. The established drawing remains available, with the added toggle and
necessary narrow-header wrapping.

The projector design removes texture and the detailed step list, enlarges the
current title/caption and key functional labels, strengthens text/route contrast,
uses thicker connectors and gives AAP strong presence while AI stays neutral
slate. Two-line status wrapping preserves complete findings. Technical detail
retains the full explanation, evidence and source, with enlarged projector-dialog
text. Motion remains finite, presenter-paced and suppressible. The mode never
requests fullscreen, browser storage, new infrastructure or external data.

Independent implementation/source review covered geometry, palette and layout;
a separate test stream added view-switch and shared-state regressions. All17
local checks passed, including both-view parity through the complete story and
word preservation during synthetic wrapping. Source checks validated all14 route
endpoints, no unrelated-node crossings, AAP hierarchy, HTML/ARIA and explicit
Pages staging. Key text contrast measures7.16:1–12.50:1. No source-level blocker
was found. These are source/fixture results: native glyph fit, browser layout
and physical projector legibility remain unverified. SVG text scales with the
available space, so uniform minimum projected font size is not claimed.

The Pages allowlist includes only the two new local runtime assets alongside
the existing frontend, and keeps the five-second artifact-settling pause. No
browser, dependency, new CI job or automation/infrastructure change was added.

Implementation commit: `0ed10dc`.

## 2026-11-12 — Keep the official Core 2.20 image unmodified

Implementation `841ae3f` replaces eight DNS lookup-plugin calls with the existing
base host's native RHEL DNS utility. One four-query batch checks both exact A
records and successful empty AAAA answers while preserving each whole-probe
retry budget. Failed DNS answers cannot count as evidence of absent IPv6. This
follows the owner's decision to avoid an extra Python DNS dependency or custom
EE. Existing base package readiness now includes the DNS utility package.

Protected numeric guards also accept native Ansible integer metadata while
continuing to reject Booleans and invalid values. Nine focused tests passed in
the actual unmodified Core 2.20.10 EE; a read-only real RHEL DNS batch validated
the output format. Existing local regression suites passed. Full fresh-target
AAP deployment remains a separate acceptance step.


### README preview implementation — 2026-11-14

Implementation `b6edddb54f95f0ce216178b591185ed6eedbaca9` adds the supplied
README screenshot and first-step link. The public README link and local image
path were independently read back through GitHub; image Git blob
`abfd9186a06b1809f9a48475ce5577f01a458cd2` matches the original 259963-byte PNG.
No runtime code or visualization asset changed; this establishes documentation
publication, not a new live remediation or browser-interaction result.


### Temporary visible task logging until clean deployment acceptance

At the owner's explicit request, implementation `a280f98ea2a6751a47a75f437e0c8c98bd22f346` sets
deployment task no_log controls to false until clean acceptance. YAML-node
comparison proves all non-logging fields unchanged. Native credential redaction
and operational safeguards remain active; job output stays private and reports
are redacted. This is a troubleshooting policy, not a new demonstrated release.


## 2026-12-09 15:14:43 CET — Preserve the website behavior in the lean implementation

The user requested a permanent main fix after the demo session and explicitly
required old functionality in the new lean CaC style: KISS, readability,
simplicity and necessity. Inspection confirmed that the audience HTML,
real outage/recovery display, nonce rounds and panic deduplication are already
preserved. The earlier approved no-monitoring-toggle design remains in place.

The observed production failure was mixed revisions: an older pinned playbook
fetched page assets from rewritten main. Lean main already renders its own
project's templates; retain that single-checkout design instead of restoring
an independent Git checkout or duplicating legacy assets.

Fix the genuine disabled-site regression with one lifecycle marker, `.enabled`,
separate from the round nonce `.armed`. Because disabled content stays healthy
for monitoring, HTTP health alone cannot distinguish a manually disabled site
from recovery. Native file/copy/stat tasks and nginx file guards prevent a
queued or in-flight Arm action from making the disabled endpoint usable. No
service, lock manager, polling framework or compatibility stack is added.

Reuse four native website-edge tasks from initial infrastructure in the normal
website lifecycle, so applying website source also applies its nginx version
without rerunning VM/DNS/frontend provisioning. Preserve HTTP redirect and ACME
renewal behavior. Matching port/rate inputs remain in private CaC. Existing
browser tests are restored against the lean template paths; deployed regression
coverage must exercise Disable followed by delayed Arm and full repeated rounds.

Work is based on published main 2.2.0 (`0d7c296`); the separate unpublished
local 2.3.0 VM-retirement change remains untouched. This is patch correction
2.2.1. Implementation: `07094a49732f7f8cbd5af44eb8806cbe441b2e29`. Actual AAP verification remains pending.

Local verification checkpoint (2026-12-09 15:21:44 CET): the changed website playbooks and
statically included tasks pass syntax checking on existing core 2.20.10,
using the already-installed controller 4.8.11 collection for included API
tasks. YAML lint and the dependency-free browser regression pass. The full
infrastructure import cannot be syntax-checked in that local environment
because its existing community.libvirt dependency is absent; nothing was
installed. These checks do not establish deployed website behavior.

## 2026-12-09 15:47:46 CET — Verify the lean website correction on the deployed test target

The user explicitly approved updating the existing test deployment and running
the website regression. Matching private CaC inputs were applied to the existing
website objects, preserving other fields; the normal project synchronization
and Enable job then succeeded. Tested source: `bdb52d08e9a27a26128f107bca3a3e58a1ee9abb`,
implementation `07094a49732f7f8cbd5af44eb8806cbe441b2e29`.

The deployed functional test completed in 120.052 seconds with zero failures or
unreachable hosts. It verified two complete nginx/Zabbix/EDA rounds and exactly
one fault, restore and rearm job per round. Disable followed by delayed Arm
kept the content healthy, hid the nonce and rejected a panic press; normal Enable
restored the starting state before round two. All nine scenario/lifecycle jobs
succeeded. This also exercised Enable twice without adding duplicate resources;
its fresh nonce and graceful reload are intentional repeatable state changes.

The legacy production compatibility pin remains in place. This acceptance does
not claim a production migration, full infrastructure run, browser rendering
acceptance or a rerun of the separate agent remediation scenario. The existing
local infrastructure syntax dependency gap remains documented above. Exact
target details and job receipts are kept only in the private companion.


## 2026-12-09 CET — Use a deployment-scoped CCNG browser origin

The user requires each vXY deployment to have its own AIOps CCNG DNS name.
The private companion derives the record from the selected deployment version;
its existing nginx reverse proxy and the CCNG application origin must agree.
This supersedes the earlier unversioned frontend choice. Development retains
its own versioned origin and belongs to a separate project. No additional proxy,
provisioner, credential source or development deployment is introduced.

This public change documents the interface only; configuration stays in private
companions. The preceding deployment workflow passed before the hostname
correction. New-origin runtime and browser acceptance remain pending. Exact
user-message time is unavailable. Related private implementation IDs will be
recorded here: AIOps configuration `140b21a144ee64fa20d5a1f079702104c66839be`;
CCNG configuration `26e5e265cfe8b7a66ae897cbbc3acbb57737e430`.


## 2026-12-09 18:49 CET — Record bounded versioned-frontend verification

The versioned frontend was applied through the existing infrastructure and
application jobs. A transient certificate-authority DNS NXDOMAIN was investigated
against provider, public and authoritative DNS before one successful retry.
Validated HTTPS, the nginx reverse proxy, CCNG 1.53.0 and Codex login passed.
The automated website test passed both recovery rounds and the disabled-button
regression. Existing guests were preserved; this was not fresh-VM provisioning.
Browser first sign-in and the CCNG-observed agent-down scenario remain pending.
Cloud CLI retirement remains gated on complete replacement acceptance.

The functional test used source `8ecdaae321db71835f85341ea35814c145425a02`;
later public commits in this rollout changed documentation only. Configuration
implementations remain the private companion commits recorded above.


## 2026-12-09 21:00 CET — Confirm browser first sign-in

The operator confirmed successful Basic authentication and creation of the
first application password. The live public session-status endpoint returns
HTTP 200 and omits the setup fields, as the deployed CCNG source specifies
once a password exists. This resolves the first-sign-in condition; it does
not yet verify the separate CCNG-observed agent-down scenario.

No application password, cookie or authenticated session was read, chosen,
reset or created by the agent. The existing operator verifier correction is
preserved in private CaC. Agent-down preflight has resumed on the selected
deployment. Cloud CLI retirement remains gated on full replacement acceptance.
This records user confirmation and read-only evidence, without executable or
configuration changes. Exact user-message time is unavailable.


## 2026-12-09 22:03 CET — Keep current deployment acceptance evidence private

Apply the existing public/private information boundary to the README: give the
generic acceptance procedure here and keep deployment-specific status and
runtime receipts in the private companion. Replace the stale live-status
paragraph with that procedure. No new runtime evidence, environment values,
job references or test timings are added to public source by this update.
No executable or configuration content changes.


## 2026-12-09 22:03 CET — Use CCNG 2.x for new deployments

The user selected the CCNG 2.x branch for new deployments. The CCNG project
owns the matching deployment automation; this consumer does not duplicate its
implementation. Record the forward-looking branch policy and consume the
published ref supplied by that project when its automation is available.
This decision does not establish implementation readiness or authorize an
upgrade of an existing installation. Exact user-message time is unavailable;
this is the recording time. No executable or configuration content changes.


## 2026-12-09 22:34 CET — Deploy CCNG main

The user's new instruction is to deploy `main`, superseding the earlier
2.x-branch selection. The released CCNG 2.0.0 is on main. New deployments
follow that moving branch; no release tag is selected as a deployment pin.
CCNG owns its deployment automation. This policy does not upgrade an existing
installation or bypass the installer's migration checks. Public documentation
contains this generic policy only; runtime receipts remain private. Exact
user-message time is unavailable; this is the recording time. Documentation
only; no executable or configuration content changes.


## 2026-12-10 15:22 CET — AIOps owns the TRA deployment entrypoint (source candidate)

The user selected AIOps ownership of the TRA-AIOps deployment job and saved
configuration, reusing AutoDeploy's general RHEL job rather than another
provisioner. Record time is shown; the exact original user-message time is not
available here. AIOps keeps its existing VM entry and Git inventory tool values
as their single sources. The control job passes only the existing catalog
use-case/exact-name selectors, then calls existing tagged CA/hosts preparation,
Claude/MCP and CCNG jobs with native controller modules.

The normal infrastructure run excludes TRA creation and defers its connection
until explicitly tagged preparation after provisioning. The existing outer
workflow uses one TRA node, avoiding a second CCNG call. Existing guest, API and
Codex-login credential attachments are reused; no source, token scope or grant
is selected or added. The existing MCP key/token integration effects remain.
No alternative workflow type, runtime helper, framework or private-file handoff
is introduced.

The source-only implementation passed its required publication review. Source
publication does not apply AAP configuration or establish live acceptance.
An existing pending appliance-verification approval remains unchanged: publishing
this code does not answer, launch or widen it. Before any later repeat-infra,
password or shutdown/restore verification, the actual operator must recheck or
pin the execution revision against that approval's earlier 2.5.1 source baseline.
Implementation commit: `c42019c9c6b41e348a0293ef319017b6cb8cd3f3` (2.6.0).


## 2.6.1 candidate — Drop the disabled website's webhook dependency — 2026-12-11 CET

Source review after an authorized disposable environment retirement found that
the website Disable job removed its markers and rendered a placeholder but left
the old panic include behind. Its literal AAP upstream remained part of nginx
configuration after that AAP's DNS disappeared. The exact include is owned by
AIOps and already selected by the website's configured name.

The proposed ordinary Disable correction removes only that exact include before
nginx validation. Enable still writes its current target; other names, shared
website content and credentials are untouched. Native file absence provides
repeat safety without a file sweeper, new component or credential. This candidate
is source-only, unpushed and not live-accepted at preparation. Root review and
actual publication remain pending. AAP instance retirement does not currently
call the Disable job, so this focused correction does not claim automatic
frontend decommissioning or close the cross-owner integration gap.

The separate complete VM removal result remains valid. Selecting any automatic
owner cleanup call/contract requires its own explained integration decision; it
is not silently introduced by this candidate.

Candidate validation: two native core 2.20.10 fixtures passed in 3.261 seconds.
They execute the actual cleanup task against owned temporary files, check its
position before nginx validation, preserve the neighboring whole-version name
and unrelated include, and verify repeated disabled cleanup plus enabled-state
preservation. Focused offline production lint passed with zero failures/warnings
across two traversed files. No live nginx, AAP job or publication was run; this
is a review candidate rather than deployed acceptance.

Local candidate implementation: `54189f217e078c0f88602a8cf07cd7071aeb0d14`. Publication remains held for root review.


### 2.6.1 narrow fix published; automatic retirement integration deferred — 2026-12-11 23:04 CET

Primary-agent combined review accepted normal source publication of the ordinary
Disable-job fix within the existing task scope. Normal SSH publication succeeded
and independent remote readback matched
`b38e2d4e41bc26e1cc6be92fb9f868709f19dea7`, containing implementation
`54189f217e078c0f88602a8cf07cd7071aeb0d14`. This supersedes the earlier candidate
publication hold for that narrow correction only. The tested executable content
is unchanged: two native core 2.20 fixtures and focused strict lint passed.

No live AIOps job or private CaC change was run for publication. The separately
authorized exact-file recovery does not establish a complete live Disable-job
test. Automatic frontend cleanup during named AAP retirement remains explicitly
deferred. The source-backed proposal is for existing named-instance retirement
to call AIOps-owned cleanup with explicitly selected configured owner files
before removing that AAP's DNS. The cross-owner call/data contract is not
selected or implemented; no broad file sweeper, new component or hidden
configuration change is introduced by this release. The v39 continuation is
independent of that deferred design work.


### 2.8.0 owning-source release checks

The updated infrastructure entrypoint passed a final core 2.20 syntax check after
the nginx read guards. Strict offline production lint passed all 19 changed/new
owning YAML files (20 encountered including imports) with zero findings. Existing
host lint uses core 2.16; native source fixtures use core 2.20. No dependency was
installed and no live nginx, DNS, certbot, guest or AAP operation was run.

This minor feature release advances the public source to 2.8.0; the existing
private 0.15.1 configuration remains compatible. Publication is verified separately
and the implementation commit ID is recorded after the code commit is known.
