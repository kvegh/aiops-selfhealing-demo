# TODO

- **Presenter extras (nice-to-have, user decision 2026-12-03 21:05 CET):**
  Zabbix map icons and the AAP jobs dashboard JavaScript of the 1.8.1 demo
  (`archive/` at commit `d50add1`) were dropped from the rewrite; bring them back as CaC if the
  presentation needs them (deferred Beads task).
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
- **Split DNS on the hypervisor (user decision 2026-12-04 16:51 CET, not
  implemented in AutoDeploy yet):** NetworkManager + dnsmasq so the
  hypervisor resolves `<name>.<internal domain>`. Until then the AIOps
  proxied frontends use VM addresses (`ip` of `aiops_infra_rhel_vms` and
  `zabbix_appliance_vm`); switch them
  to names once it exists.
- **Delete the temporary zabbix-legacy** playbook and its configuration
  once the Zabbix CaC is verified.
- **Pin containers.podman** in `collections/requirements.yml` to the
  certified version the hub synced on the first deploy.
