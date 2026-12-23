# TODO

Deferred work below is maintained here independently of old task databases.
The user requested this transfer on 2026-12-13 (CET); historical Beads IDs are
trace references. Active work and unanswered decisions stay in live tracking.
Scores are the agent's estimates, and documenting or transferring a task does
not implement it or authorize a deployment, retirement or credential change.

- **Presenter extras (deferred; 3/10):** Consider useful map icons and AAP jobs
  dashboard elements as CaC if needed. Reconcile archived 1.8.1 code (`d50add1`)
  with the current design; finish with verified presenter behavior.
  Source: `bead-wd-0gnz.45.15.4` (agent estimate).
- **Secret rotation (separate step, user decision 2026-12-03 22:01 CET):**
  the values were moved unchanged; rotate the Event Stream login, Zabbix
  passwords, registry login, Vertex ADC, Basic auth (partly exposed in a
  chat on 2026-12-03) and the old machine credential password; then drop
  `vaulted_aiops_playbook_vault_password` (only key of the archived myvars)
  and the unused `vaulted_aiops_zabbix_basic_auth_password` copy.
- **Removing objects from CaC, way B (user decision 2026-12-04 16:39 CET):**
  a job deletes objects marked absent, verifies, then removes the entries
  from Git. Until then: set `state: absent`, run the apply, delete the entry
  by hand.
- **Frontend cleanup during AAP retirement (deferred; 8/10):** Agree the owner
  integration for one named instance; current hooks are not proof. Preserve
  unrelated resources and later edits; verify cleanup on an authorized disposable
  target. Source: `bead-wd-r1wn` (agent estimate).
- **Frontend user management (deferred; 8/10):** Agree users and per-user design;
  include CaC in AIOps/AutoDeploy. Preserve unrelated users/routing; Vault-encrypt
  secrets/hashes in private CaC and suppress secret output. Verify safe repeats,
  frontend login and current operator guidance. `bead-wd-dv2` (agent estimate).
- **Website fail2ban ownership gap:** the 2026-11-19 decision leaves the
  package and SSH jail in base and assigns nginx jails to AIOps. Current
  AutoDeploy still documents that split; lean AIOps contains no jail setup.
  The rewrite deliberately dropped old per-session jail toggles. Reconcile
  the intended protection with the current demo scope before implementation;
  do not restore the retired toggle code or claim this is deployed. Preserve
  the upstream web-ports-only ban policy; nginx jails must not block SSH.
- **First successful deployment (open, 2026-12-21 18:04 CET):** deploy a new AAP on the
  hypervisor with the new VM inside the launch limit (`<hypervisor>:<new AAP VM>`),
  deploy `aiops_selfhealing` to it, then run **AIOps - Functional Test**. If Base
  **Deploy defined VMs** fails again, read its log on the target first. Then
  verify the stable alias, certificate and Base DNS/proxy jobs live.
- **Read access to target AAP logs (open):** the agent host cannot reach AAPs on
  the other hypervisor's private network; choose an access path and the vault
  password source for its MCP token.
- **AutoDeploy follow-ups (owned by AutoDeploy, proposed):** document the required
  `<hypervisor>:<new AAP VM>` limit for **Deploy AAP VM through Base** and make
  stage 52 stop early when the guest is outside the limit; correct the stage 52
  "No launch limit" header.
- **Stable website alias — button round (open):** the alias is live on v56
  (checked 2026-12-22 19:36 CET: CNAME, certificate and pages for both names).
  A panic-button round through the alias is not yet tested; the site was
  disabled at the check.
- **SSH host-key verification (future; user decision 2026-12-21 09:09 CET):** the
  hypervisor connections still disable host-key checks. The planned fix is
  an SSH certificate authority, tracked in the AutoDeploy repository's
  `TODO.md`; switch AIOps to strict checks when it exists.
- **Live verification of 2.18.0 (modular TRA):** run the core 2.20 test
  suites. Deploy Base, `tra`, `command_center_ng` and `aiops_selfhealing` in
  that order on an authorized AAP, then run **AIOps - Deploy TRA** twice
  (second run without changes) and *AIOps - Functional Test* (website and
  agent-down rounds, 2.21.0).
- **TRA interface check (open):** confirm that **Setup Claude agent** registers
  the AAP MCP server under the name in `claude_aap_mcp_server` (private
  inventory, `aap-mcp`), installs Podman and enables the user runtime, and does
  not overwrite the AIOps permission profile on a later run.
- **Remove old objects on upgraded AAPs (open):** delete *AIOps - Deploy
  Claude and MCP*, the credential *AIOps Claude Vertex AI* and its type where
  they exist; the CaC deployer does not delete them.
- **Further verification:** formal after-rewrite review and a deliberate
  repeat-run/idempotency review remain separate deferred work. Source tests and
  the previously accepted demos do not complete them. The 2.6.0 TRA entrypoint
  also needs its own authorized live module/API/RBAC and functional acceptance.

Previously listed prerequisites, now resolved or superseded:

- `containers.podman` is already pinned to **1.21.2** in
  `collections/requirements.yml` and the private Hub declarations. The
  2026-12-04 assessment selected community/Galaxy content; it is not certified.
- The user withdrew hypervisor split DNS on **2026-12-04 18:43 CET**. Keep
  address-based proxy upstreams from private CaC. The former instruction to
  switch them to guest names is superseded; do not resume it from old notes.
- Legacy CloudCLI replacement acceptance and verified absence were completed
  for the recorded rollout. Preserve historical code/documentation; this does
  not authorize removing a different installation. Fresh acceptance evidence
  and its limits are in the private companion.

Older 1.x import-only workflow, per-instance writer/capture and workload-teardown
proposals are historical/deferred designs. Reconcile them against the lean
rewrite and current generic VM jobs before proposing implementation; old task
records do not select those designs or authorize execution. Live ownership and
status stay in Beads rather than this document.
