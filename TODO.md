# TODO

Deferred work below is maintained here independently of old task databases.
The user requested this transfer on 2026-12-13 (CET); historical Beads IDs are
trace references. Active work and unanswered decisions stay in live tracking.
Scores are the agent's estimates, and documenting or transferring a task does
not implement it or authorize a deployment, retirement or credential change.

- **Presenter extras (nice-to-have, user decision 2026-12-03 21:05 CET):**
  Zabbix map icons and the AAP jobs dashboard JavaScript of the 1.8.1 demo
  (`archive/` at commit `d50add1`) were dropped from the rewrite; bring them back as CaC if the
  presentation needs them. Retained from `bead-wd-0gnz.45.15.4`, necessity 3/10;
  reconcile useful parts with current CaC without reviving the retired stack.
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
- **Frontend cleanup during AAP retirement (`bead-wd-r1wn`, deferred):**
  Integrate AIOps frontend cleanup with retirement of an explicitly named AAP
  instance. The existing Disable job's webhook-include cleanup is not a full
  frontend decommission hook. Define ownership, exact cleanup scope and
  preservation boundaries before implementation. Reconcile the current owning
  reversal hooks and RemoveUseCase lifecycle first: their existence does not
  prove named-AAP retirement calls them. Preserve other versions, shared
  resources and later edits; verify only on an authorized disposable target.
  Necessity 8/10. See the
  [current playbook limits](README.md#playbooks).
- **Frontend user management:** retain the requested CaC-backed management of
  intended web-login users without overwriting unrelated entries. The current
  protected full-file authentication apply and the accepted operator correction
  do not prove a separate per-user management capability. The exact future
  user set and implementation remain to be confirmed in that work. Include the
  agreed automation and required AAP configuration in AIOps deployment through
  AutoDeploy. Preserve unrelated users/routing, make repeats safe, keep settings
  in the private CaC and secret inputs/hashes Vault-encrypted with secret output
  suppressed, and verify authentication through the intended frontend. Keep the
  operator/deployment procedure current and consult on architectural choices.
  Retained from `bead-wd-dv2`, necessity 8/10; the earlier documentation-only
  notification task `bead-wd-1xi` is
  complete, while this implementation is future work.
- **Website fail2ban ownership gap:** the 2026-11-19 decision leaves the
  package and SSH jail in base and assigns nginx jails to AIOps. Current
  AutoDeploy still documents that split; lean AIOps contains no jail setup.
  The rewrite deliberately dropped old per-session jail toggles. Reconcile
  the intended protection with the current demo scope before implementation;
  do not restore the retired toggle code or claim this is deployed. Preserve
  the upstream web-ports-only ban policy; nginx jails must not block SSH.
- **Further verification:** formal after-rewrite review and a deliberate
  repeat-run/idempotency review remain separate deferred work. Source tests and
  the previously accepted demos do not complete them. The 2.6.0 TRA entrypoint
  also needs its own authorized live module/API/RBAC and functional acceptance.
- **Delete the temporary zabbix-legacy** playbook and its configuration
  once the Zabbix CaC is verified.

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
