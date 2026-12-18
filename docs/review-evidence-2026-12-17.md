# AIOps review evidence

## Review findings and improvements

**18 December 2026 CET · Source reviewed in part. Formal acceptance remains open.**
This update covers the findings through AIOps 2.10.0 (`572b90a`) and the
target readiness checks. The [original assessment](#exact-baseline-and-scope)
below records the earlier versions, tools and limits. Its references to
`claude-mcp.yml` and key scanning describe the earlier implementation.

### Before deployment

| Finding | Effect and verification needed |
| --- | --- |
| Shared Hub requirements | Replacing the two remote requirement lists with the AIOps lists would drop five existing requirements. No removal was observed. The paired `additive-hub-yfif` branches implement the approved merge in AutoDeploy 1.21.0 (`e200146`) and AIOps configuration 0.19.0. Verify that every original version remains after synchronization and that a second run makes no change. The branches have not run on the target. |
| Six missing collection versions | The target Hub served 8 of the 14 [required versions](../collections/requirements.yml). Verify the six versions below from the correct repositories and confirm that project synchronization succeeds. Moving the requirements earlier in configuration fixed the order only. |
| Missing launch option | The deployment catalog and launch form did not offer AIOps. Verify that the catalog entry appears in the form and selects the intended workflow before launch. |
| SSH host identity | [Infrastructure setup](../playbooks/aap-infra.yml) disables host key checks. The [Linux MCP task](../playbooks/tasks/claude-linux-mcp.yml) now reads the guest key through inventory and enables strict checking for later connections. The first connection still needs a trusted key. Verify the complete path, including inventory and Base settings, and test rejection of a changed key. |
| Host memory | Planned guest allocations leave little memory for the host if all guests use their full allocation. Check actual free memory, peak demand and host overhead together before launch. No memory failure was observed. |

The missing pins were `ansible.netcommon 8.8.0`, `ansible.utils 6.1.1`,
`community.zabbix 4.3.0`, `community.mysql 4.3.0`,
`community.postgresql 5.1.3` and `community.windows 3.3.0`.

### Corrections and remaining checks

- **Corrected in source.** The Claude job could report success after exit
  codes 1 and 124. Version 2.9.1 requires a zero exit code. Regression tests
  reproduced the defect and verified the fix. Version 2.9.2 documents the
  webhook and all 35 command and raw task sites. Version 2.10.0 separates
  the Linux and Zabbix jobs. Its focused checks passed for 10 TRA cases,
  10 Claude cases and two configuration cases.
- **Test coverage.** Repeat full lint with the pinned Zabbix collection.
  Run the four XML cases with `lxml`. Check that the [invalid UUID test](../tests/test_infra_lifecycle.py)
  fails for the expected validation error even when all dependencies are present.
  Record APME analysis results and resolve the [other evidence gaps](#tools-completed-checks-and-missing-evidence).
- **Runtime and acceptance.** The target image check does not establish
  which collections a job loads. Verify the execution environment and
  resolved versions inside the job, including `ansible.controller 4.8.11`.
  Local checks used 4.8.8. Complete the full deployment, browser sign-in,
  incident recovery and repeat run on the same reviewed revisions.
  The proposed acceptance scope below describes the evidence to collect.

## Exact baseline and scope

The remainder records the 17 December 2026 CET assessment. At that time the
full AAP test had neither approval nor results for this review.

- Public executable correction: `ebc18e7b86ba66ae0e46a42ba810fcac9eaf86ac`, version
  2.9.1. Base integration is `49109f827562f391524bcda6f26a4a578800332a`.
- Current private source: 0.17.0, implementation `5372ec5`, documentation
  `b6f27b6`. This moves the same fourteen Hub requirements and remote/repository
  sync definitions into `usecase-infra`, before the first prerequisite project
  sync. It retains all versions/providers. Earlier 0.16.0 source review baseline
  was implementation `af5c5d57ef5f1ccc477cf26ed21e66ea5cd52a2b`, docs `c06533b`.
  No decryption or protected profile changes.
- [Full review policy](https://github.com/kvegh/Agent_generated_code_review/blob/ee8db41797988d4e9b9fbfdf7c7b66f4dc410a36/README.md):
  `ee8db41797988d4e9b9fbfdf7c7b66f4dc410a36`, freshly checked upstream.
- [Whole CoP guide](https://github.com/redhat-cop/automation-good-practices/tree/fb5fcd6f03c544909dbad352a352b421c41d7203):
  `fb5fcd6f03c544909dbad352a352b421c41d7203`, freshly checked upstream; unchanged
  from the policy's initial reference. All thirteen source sections, their
  explanations/qualifications/examples, and included role/inventory examples
  were read. External linked projects are references, not reviewed AIOps code.
- Reviewer: native agent source assessment; primary agent separately inspected
  the focused owning wrapper/shared-job source. This is not human verification.
- Scope: current one-AAP demo deployment, its website/EDA and agent-recovery
  workflows, target-local prerequisite, shared Base VM calls, protected inputs,
  supporting code and documented recovery boundaries. No universal portability,
  production hardening, deletion/reversal acceptance or new component selection.

The current official AAP 2.7 Develop PDF was read online for the relevant
create/test/publish, role/collection, PAH and EE consumption procedures (pages
39–59). Its HTTP last-modified date is 24 November 2026. This differs from the
policy's July edition reference; page topics already differ. No retired local
manual was substituted. Full current target-specific EE/security procedures and
a selected CIS product/version/profile/control list remain pending. The online
Secure PDF was reachable directly; its relevant full assessment is not claimed.

Source 2.9.2 implementation `05bb2560f370d3af7e5e05ac28dd243e008faf6d` is a
published comment/documentation maintenance patch, verified through fresh SSH
remote main readback. It links the existing
capability reasons at the webhook and command/raw execution points. YAML parsing
and comment-stripped webhook comparison verify that all fourteen changed YAML
files and the webhook retain the 2.9.1 executable behavior. All 35 command/raw
execution sites have a resolving local rationale link. No new tests or runtime
checks were added or repeated for comments. It does not resolve any runtime/tool/trust/test gate.

Public 2.9.3 implementation `b2e47c94848e19f13df9a0b94a8bee09175a979a` updates only the
collection-manifest comment and matched private version/staging documentation.
Fresh SSH remote main readback verified its publication. The parsed fourteen-entry manifest is unchanged.
The private source-order fix does not clear local missing-collection, APME,
selected-runtime, SSH trust or full AAP functionality evidence gaps.

## Actual findings and dispositions

| Finding | Evidence and consequence | Disposition |
| --- | --- | --- |
| Hub pins declared after the prerequisite project needed them | Earlier private staging kept the fourteen Hub requirements and remote/repository sync declarations in aap-content, after the infrastructure project could need them. | **fixed in source** by private 0.17.0 (`5372ec5`): declarations now live in usecase-infra with unchanged pins/providers. No current target failure is claimed; target Hub state, actual sync and runtime acceptance remain unverified. |
| Nonzero Claude process could pass | `playbooks/claude-analyse-fix.yml`, Run Claude and final assertion: `failed_when: false` retained output, but the final guard omitted `rc`. A native fixture reproduced success for exits 1 and 124 with non-error JSON and recovered trigger. | **fixed** in `ebc18e7`: require zero exit after existing report/recovery steps. No model or live incident was used to establish this source defect. |
| SSH trust chain lacks established authenticated pins | `playbooks/aap-infra.yml`, Add the hypervisor / Add the RHEL VMs, retain the bypass introduced in `73583dc`. The owning private host definitions and shared Base VM connection data also contain bypass policy. Linux MCP uses an unverified ssh-keyscan first-use read in `claude-mcp.yml`. | **unresolved** security disposition. Removing public overrides alone does not repair the chain. Existing Setup known-host inputs demonstrate a pattern, not approved pins. Authentication source and rotation decisions remain unresolved; no trust/credential/global setting is changed and no interception incident is claimed. |
| Some supporting execution points lack a linked rationale | Webhook header and several existing command/raw call sites explain intent but do not all link the relevant README section. | **fixed** by source 2.9.2 for the webhook header/caller and all 35 existing command/raw task sites. Existing suitable links were retained; new links resolve to the relevant README capability sections. Parsed automation is unchanged; this is not formal acceptance. |
| No separate quick overview | No TLDR existed in tracked source. | **fixed** by this documentation delivery; linked from README. |
| No published process overview | No tracked GitHub Pages overview or deployment procedure exists. | **unresolved** documentation requirement. A new site/pipeline is not selected by this review. A repository diagram helps source reading but does not establish Pages publication. |

The separate read-only trust assessment (`bead-wd-ocjb.4`) traced both public
and protected owner-side connection sources. Vendor appliance bootstrap retains
native policy, while the other aliases and Linux-MCP scan need end-to-end trust
assessment. Existing known-host input patterns do not prove approved
fingerprints. A bounded pin approach does not inherently need a new CA or
service, but no authenticated pin source, replacement or rotation rule was
selected. This comment/link patch leaves the entire trust chain unchanged.

Do not treat missing tooling, an unavailable collection, or an untested scenario
as an observed application defect. The former missing prerequisite/old owner
paths/direct-role integration were corrected by 2.9.0; this review does not
invent further application rewrites. The native process fix starts a new full
review cycle on its corrected executable revision. The following evidence is a
source-stage record of that cycle, not closure of its mandatory gates.

## All thirteen CoP areas

The directive ledger below records source evidence and the disposition of each
applicable instruction. Role/plugin-specific subdirectives are explicitly
accounted for where the project has no production implementation of that type.
`pass` means the named source property only. It never means functional acceptance.

| Area and pinned upstream source | Directive coverage and actual evidence | Outcome |
| --- | --- | --- |
| [Structures](https://github.com/redhat-cop/automation-good-practices/blob/fb5fcd6f03c544909dbad352a352b421c41d7203/structures/README.adoc) | Simplicity and declared structural ownership: README Current Base integration / Playbooks; private prerequisite then app workflow; native shared VM jobs, one owning CLI boundary, no custom runtime framework. Type/function/component examples are guidance, not a requirement to wrap each existing play in a new role. | pass for source structure; functional outcome unresolved |
| [Naming](https://github.com/redhat-cop/automation-good-practices/blob/fb5fcd6f03c544909dbad352a352b421c41d7203/naming_conventions/README.adoc) | Descriptive consistent names; owner-selected repo name retained. Existing playbooks mix underscore/hyphen action names and existing AAP names use spaces/case. Git subjects follow the workspace's imperative rule rather than conventional prefixes. New prerequisite name is fixed by the owner. | accepted deviation: preserve public/private consumers; see deviation costs below |
| [Roles](https://github.com/redhat-cop/automation-good-practices/blob/fb5fcd6f03c544909dbad352a352b421c41d7203/roles/README.adoc) | No project-authored `roles/` tree. See the role-only ledger below. Imported certified firewall role is pinned in requirements; vendor dependency behavior and exact target compatibility still need runtime evidence. | justified not applicable for authoring rules; dependency/runtime unresolved |
| [Collections](https://github.com/redhat-cop/automation-good-practices/blob/fb5fcd6f03c544909dbad352a352b421c41d7203/collections/README.adoc) | No authored collection or collection-wide role defaults. This is a playbook project with exact collection requirements and LICENSE. No vendored installed collection tree. Collection packaging, namespace, implicit vars, generated plugin docs and per-collection license rules do not require creating a new collection. | justified not applicable for own packaging; consumption checked separately |
| [Playbooks](https://github.com/redhat-cop/automation-good-practices/blob/fb5fcd6f03c544909dbad352a352b421c41d7203/playbooks/README.adoc) | Native task files isolate shared callers; no mixture of roles/tasks sections in the changed entry. The three admitted tag paths have complete purposes and always checks; tests cover their isolation. Always-visible child receipts and PASS/error messages intentionally have no verbosity gate. | pass for changed tag/order source; accepted deviation for essential debug output |
| [Inventories](https://github.com/redhat-cop/automation-good-practices/blob/fb5fcd6f03c544909dbad352a352b421c41d7203/inventories/README.adoc) | Shared owner inventory is SSOT; saved desired guest vs imported actual guest are compared. Native directory/hostvars supports current structure. See the inventory subdirective ledger. | pass for selected source boundaries; deployed convergence unresolved |
| [Plugins](https://github.com/redhat-cop/automation-good-practices/blob/fb5fcd6f03c544909dbad352a352b421c41d7203/plugins/README.adoc) | No production custom module/action/filter/lookup/inventory/callback/module_utils tree. Test-only temporary Controller substitutes are inventoried below. Python intent/docstrings exist; AST parsing passed. | justified not applicable for production plugin distribution; test style deviations below |
| [Coding style](https://github.com/redhat-cop/automation-good-practices/blob/fb5fcd6f03c544909dbad352a352b421c41d7203/coding_style/README.adoc) | Every naming/YAML/Jinja/Ansible/wrapping instruction is addressed in the subdirective ledger. Focused strict lint passed; full lint is incomplete for missing local dependencies. | mixed source dispositions; full gate unresolved |
| [AAP CaC](https://github.com/redhat-cop/automation-good-practices/blob/fb5fcd6f03c544909dbad352a352b421c41d7203/aap_configuration/README.adoc) | Private `usecase-infra` and `aap-content` define projects, credentials, inventories, templates, workflow and EDA. Owner deployer applies native filetree/dispatch order. See CaC ledger. | source declarations present; recreation/repeat unresolved |
| [Git/versioning](https://github.com/redhat-cop/automation-good-practices/blob/fb5fcd6f03c544909dbad352a352b421c41d7203/git_workflow/README.adoc) | One owning main; SemVer VERSION and matching README/history. Existing demo references main and separate owners have separate versions. Exact executable commits, not a branch label, must freeze acceptance. Hosted protection/tag/CI policy was not changed or proven. | workspace decisions retained; promotion/host settings unresolved |
| [Testing](https://github.com/redhat-cop/automation-good-practices/blob/fb5fcd6f03c544909dbad352a352b421c41d7203/testing/README.adoc) | Fast native source tests, meaningful names, production lint, existing deployed website test; no authored roles/custom runtime plugins requiring new Molecule/pytest scaffolding. Repeat/idempotence/AI acceptance still need real AAP. | partial source evidence; mandatory final gate unresolved |
| [CI/promotion](https://github.com/redhat-cop/automation-good-practices/blob/fb5fcd6f03c544909dbad352a352b421c41d7203/cicd_and_promotion/README.adoc) | No tracked pre-commit/CI pipeline/release manifest for this source. Local checks and native AAP workflow are distinct from CI. No external deployment pipeline or multi-environment framework was introduced. | unresolved automated gates; demo-scope alternatives below |
| [Security](https://github.com/redhat-cop/automation-good-practices/blob/fb5fcd6f03c544909dbad352a352b421c41d7203/security/README.adoc) | Private encrypted secret values/AAP credential inputs; redirect-safe private downloads, mode-0600 scratch, no secret workflow artifacts, guarded ownership. RBAC, rotation, history scan, image SBOM/vulnerabilities and target security controls lack current verification. | source safeguards observed; required security evidence unresolved |

### Role-only and plugin-only directives

No own production role exists. Therefore each role-specific requirement has the
same **justified not applicable** result, evidenced by the tracked file inventory:
functional role interface; common-role hierarchy; Galaxy skeleton; role SemVer;
role/module/internal-variable/tag prefixes and role-name restrictions; provider
selection/default fact; distribution/version vars; collection packaging; first
and repeat check-mode behavior; role idempotence; minimal required facts;
platform variable ordering/uniqueness; most-specific task selection with
first_found/absolute paths/fact brackets; provider files; managed-template marker,
no date churn, backups and replaced-file documentation; role-relative includes;
constants/defaults/documented required inputs; FQCN/RFC examples; each README
interface/capability/outcome/rollback/idempotent/atomic field; configurable group
names; subtask prefixes; and `meta/argument_specs.yml` validation. These are not
silently dropped. General equivalents in playbook source are assessed below.

For absent production plugins, developer-guide/PEP8 rules, documentation for all
plugin types, reST docstrings, type hints, pytest, consistent argspecs, small entry
files/shared utilities, plugin-builder scaffolding and clear errors are likewise
**justified not applicable** as production plugin requirements. Temporary test
substitutes have intent headers, limited fake interfaces and native regression
coverage. Their missing exhaustive type/reST annotations and stdlib unittest
choice are **accepted deviations**: adding a plugin development stack would not
improve deployed behavior and adds dependencies. Revisit if promoted to runtime
code. This does not claim that syntax parsing establishes test correctness.

### Inventory directives

| Directive | Outcome and evidence |
| --- | --- |
| One authoritative source per data item | pass: existing owner inventory and AIOps saved profiles remain owners; no copied keys/settings in public code. |
| Separate actual and desired state | pass: saved-inventory snapshot precedes add_host aliases; imported guest is separately compared before provisioning. Real provider state/repeat remains unresolved. |
| Structured directory inventory | pass: owner `inventory/` is consumed natively; selected hostvars preserve group/host precedence. |
| Inventory-driven host execution instead of private host lists | accepted deviation: AIOps retains its approved small saved guest list; Base owns actual per-guest inventory provisioning. Converting saved profiles into a second inventory would duplicate data and change ownership. Exact single-guest selectors and full/runtime isolation are tested. |
| Restrict variable levels; avoid unnecessary include_vars/scopes | accepted deviation: runtime private checkout/Vault loading requires include_vars; scoped constants and facts route separate plays. Namespace boundaries and load order are explicit. No arbitrary precedence framework. |
| Desired state from inventory rather than ephemeral extra vars | accepted deviation: Base Define receives the necessary saved non-secret profile fields then persists its native definition; the owner retains the original desired state. The public/private routing inputs do not become a second source of desired configuration. |

### Coding directives

| Instruction group, including subordinate rules | Outcome and source evidence |
| --- | --- |
| Valid snake_case identifiers; no special variable characters; descriptive names; avoid numbering; name plays/tasks/blocks; imperative names; restrained abbreviations | pass for changed source/native lint; accepted deviation for existing public filenames/AAP resource spelling. No migration only for style. |
| Two-space indentation; indented lists; long-expression folding; list-form long AND conditions | pass in changed files. Full lint cannot complete until collections are available; no whole-source style pass claimed. |
| Role syntax checks | justified not applicable for absent roles; whole-play syntax coverage is unresolved where community content is unavailable. |
| YAML task arguments rather than key=value; true/false booleans; positive boolean names | pass in changed calls; existing command free-form strings are module interfaces, not key=value task syntax. Full lint remains incomplete. |
| Routine task names instead of redundant comments; brief comments for non-obvious intent | accepted deviation where the authoritative review policy requires short reason/goal/solution comments, even when CoP prefers fewer comments. The scoped webhook/command/raw rationale links were repaired in 2.9.2; other source dispositions remain as recorded. |
| Jinja whitespace; .yml; quotation conventions; minimal unnecessary quotes | native lint supports changed source. Double-quoted Jinja and existing mixed separators are accepted stable conventions; mass reformatting costs review effort without a demonstrated defect. |
| Use JSON only for generated/structured data; split distinct long templates; prefer filters for complex data transformation | pass for `to_nice_json` configuration output and bounded native filters. Existing lifecycle data expressions remain complex but isolated, guarded and source-tested; no new custom filter is justified merely by line count. XML cases still lack lxml. |
| Preserve literal template-like text with unsafe/quoting | no literal-template defect established; use actual core 2.20 trust semantics, not an obsolete blanket workaround. Python source fixtures deliberately tag source templates. |
| FQCN for modules/plugins | pass for changed runtime; full discovery unresolved. Temporary fake test collection is explicitly test-only. |
| Idempotence; lazy evaluation; dedicated module before command/shell; justified command comments | saved guests reused and imported state checked; actual repeat unresolved. Specific non-native capability gaps are below. The scoped command/raw links are repaired in 2.9.2; actual full lint/live gates remain unresolved. |
| Cast bare when booleans; split complex task files; use bracket access where keys collide | native lint supports changed conditions; existing clear dot access to fixed non-colliding keys retained as accepted deviation. No global access-style rewrite. |
| Avoid meta end_play | no end_play identified in active caller; reset_connection in appliance bootstrap serves a different purpose. |
| End-position dynamic task text; avoid variable play names and loop-variable task names | pass for changed source/static names and loop labels. Full lint remains incomplete. |
| Do not overwrite inputs/defaults with set_fact; use smallest scope | routing/results have distinct names; saved inventory snapshot intentionally crosses plays. Existing global facts remain a bounded playbook interface, not role-default overrides. |
| Do not hide assertions with ignore_errors | no blanket ignored assertions in new calls. Appliance probes deliberately collect failure then require verified login before credential changes. Claude exit handling was fixed. |
| Old Jinja eq/equalto restriction and its AAP2.x exemption | accepted supported-context exception: local source tools use current Jinja/core; do not replace exact equality with regex merely for EL7 control nodes. Actual selected EE compatibility remains unresolved. |
| Prefer handlers to changed tests; reusable include/import; batch package lists | existing agent service handler and native task reuse retained; package lists used where appropriate. Changed-operation provenance is not a service handler trigger. |
| Generic modules when adequate, specific platform modules when required | RHEL-specific dnf and certified firewall serve declared RHEL scope; generic user/file/service remain native. No portability expansion implied. |
| Prefer structured config modules/templates to complex lineinfile | small agent/hosts-file changes are bounded; replacing whole files would overwrite unrelated settings. Comment/link completeness is still unresolved. |
| copy for static/binary/remote content; template with .j2 and recognizable destination names | templates retain destination-related names; mode-0600 serialized context/secret blobs use copy deliberately. A speculative future template is not a reason to duplicate files. |
| Type casts for numeric/boolean public operations | shared Define types and imported equality are explicit; native fixtures cover these forms. Actual survey acceptance verified separately through AAP is pending. |
| Wrap Jinja/conditionals/long URL strings; reuse computed subexpressions | folded source expressions and scoped shared dictionaries used. Full-source line/style gate remains incomplete; no broad pass inferred from focused lint. |

### CaC, Git, testing, CI and security subdirectives

| Directive | Outcome and evidence |
| --- | --- |
| All AAP objects declarative; ordered dispatch; shared vs coupled object grouping | source declarations exist in private filetree. Native deployer order is reused. Owner-approved filetree layout differs from example group_vars/JT bundles; accepted structural deviation avoids moving stable resources. No reconstruction proof yet. |
| CaC environment scoping; secret lookups/Vault; exact configuration collection version | protected owner/source boundaries are retained. The generic deployer owns its exact pinned CoP dependencies. Private 0.17.0 now prepares the existing Hub definitions in the prerequisite stage; actual target Hub/runtime availability remains unresolved. |
| Repeat CaC/check preview; pipeline application instead of workstation-only deployment | unresolved deployed repeat/check behavior. Normal entry is the existing AAP deployer, not a developer workstation. No new CI installation selected. |
| One main; short-lived work; suitable version scheme; immutable release tag/promotion; synchronized versions; avoid mutable production refs | one main and SemVer observed. Owner-approved demo uses mutable main and distinct component versions; freeze exact public/private/EE dependencies for acceptance. No production portability/promotion claim. Release tag, hosted protection and promotion evidence remain unresolved. |
| Main review/CI/no-force protections; breaking-change documentation | standing owner source-publication workflow overrides a mandatory PR-only process; no forced history or protection change. README documents matched Base/private requirements. Hosting controls not independently verified. |
| Early tests/production lint; role Molecule/platform matrix; custom-plugin pytest; idempotence; meaningful test names | prior focused native evidence retained; new guard regression passed. No own roles/custom runtime plugins need a new test framework. Actual repeated deployment/state and final AAP workflow remain unresolved. |
| Pre-commit syntax/lint/secret/format checks; same checks in CI; fast cache/parallel pipeline | unresolved automation: no tracked hooks/pipeline. Existing manual/native checks are evidence, not CI. Do not install a framework or claim a five-minute CI target was measured. |
| Separate test vs release credentials; Dev/QA/Prod gates; PR size/title/config/docs/conflict checks | owner demo scope has no selected enterprise promotion chain. CAB/multi-environment machinery is not added. Native permissions and source publication remain separate from deployment authority. CI guarantees remain unresolved. |
| Release manifest with commit/collection/EE/environment; rollback procedure | exact source revisions recorded here; runtime manifest/EE digest missing. Preserve existing recovery/retirement holds rather than promise automatic rollback of app data. |
| No plaintext secrets; credential objects; Vault/env lookup alternatives | source references existing protected credentials. User-specific private non-secret configuration exception takes precedence over policy's stricter blanket encryption wording; secret values remain encrypted. Full history scan is unavailable, so no secret-clean certification. |
| Secret scanning in hooks/CI; server push protection | unresolved: Gitleaks/detect-secrets absent on inspected PATH; hosted settings not verified. No disabling/overriding protection to pass a test. |
| Least privilege for service/deploy/CI accounts; periodic permission/credential/RBAC audits | source separates Machine/API/EDA credentials and read-only diagnosis; actual grants/token scopes/audit cadence are unverified. No new grant or credential source selected. |
| Rotation of API/SSH/admin/service credentials | existing persistent keys/root hash are intentionally reused; do not silently rotate. Rotation/revocation procedure and applicable scope remain unresolved. |
| Image scan/SBOM/Python audit; severity thresholds per environment | unresolved: actual immutable target images and accepted thresholds missing; no scan tools installed. Proposed tools are not completed checks. |
| Git audit trail and environment network isolation | source/history provide change evidence; physical network segmentation and access enforcement were not assessed by source review. Single-AAP fixed identities do not authorize deployment on another target. |

## Supporting implementation inventory and alternatives

No production custom Ansible plugin/module or Python/PowerShell helper is shipped.
The following table covers project-authored executable code, native command
boundaries and generated configurations. Supporting test substitutes are not a
runtime transport or replacement controller implementation.

| Locations and actual caller | Purpose, input/output, effects and context | Certified/native alternative and disposition; necessity 1–10 |
| --- | --- | --- |
| `playbooks/files/zabbix-event-stream.js` ← zabbix-config webhook media type | Parse monitoring fields; HTTP POST with Basic header; fail on non-2xx; runs inside Zabbix, not on the EE. No credential in event payload. | Retain, 8: shipped EDA media type lacks this authenticated-header behavior in the documented project baseline. Native AAP/EDA collections manage objects but do not execute inside Zabbix's webhook engine. Verify current vendor template/real delivery during acceptance. Header and Ansible caller now link the existing README rationale (2.9.2). |
| `web/index.html.j2` script ← aap-infra/demo_website template | Browser polling, nonce/disarmed state, HTTP request, race/cache feedback and DOM transitions. No browser credential; nginx owns upstream key. | Retain, 9: Ansible cannot implement browser event handling. Existing JS/native deployed-round tests cover distinct boundaries. It renders same-origin owned content; no claim of an observed injection issue. |
| `web/content.html.j2`, `web/disabled.html.j2` and nginx templates | Generated static browser content/edge routing; server-side nonce, POST/size/rate gates, verified upstream TLS and protected auth include. | Retain, 8: native template deployment; no runtime Python helper. Changing UI content only to satisfy role layout has no value. |
| `claude-analyse-fix.yml` Run Claude | Native timeout/CLI argv; alarm-only input; session JSON/output then AAP job/recovery observations. Existing permissions/model unchanged. | Retain CLI, 8: no selected certified module provides the native persisted agent/session interface. Fixed exit guard; official CLI procedure defines process result contract. |
| `claude-mcp.yml` loginctl, ssh-keygen, ssh-keyscan, claude mcp list | Bounded OS/account/SSH and MCP handshake commands; key generation uses creates; discovery reads a target host key without independent authentication; probe expects three servers. | Retain pending bounded validation, 7: linger/discovery/CLI handshake lack equivalent selected module behavior. builtin user key generation could replace ssh-keygen, but would need exact custom key-location/account behavior tests; no runtime defect established, so no gratuitous migration. TOFU and diagnostic output need actual trust/RBAC assessment. |
| `claude-*.json.j2`, `zabbix-mcp.toml.j2`, `files/CLAUDE.md` | Generate mode-0600 agent/MCP settings and operational rules; rootless containers/read-only mounts/diagnostic-only servers; allow existing AAP remediation launches. | Retain, 9: configuration, not a custom policy engine. Native serialization/template modules suffice. Actual permission enforcement and safe remediation choice remain live-test obligations. |
| `deploy-zabbix-appliance.yml` raw probe/account/key/sudo/root-hash blocks | Native shell on vendor Python3.6 appliance: quoted inputs, compare-before-install, visudo, shared-login verification before root rotation; stable Vault hash. Side effects limited to already approved appliance administration. | Retain, 8: selected core2.20 modules require newer target Python; replacing vendor Python/package stack is outside this scope. Builtin user/file/authorized_key would otherwise fit. Eight source bootstrap cases exist; real login/repeat still unverified in this review. |
| `deploy-infrastructure.yml` child argv | Existing credentials obtain two private checkouts; source owner/target/tag checks; native inventory + Vault/context; no nested output; always cleans exact scratch, including SSH key. | Retain, 8: static import_playbook parses before downloads and cannot provide whole-play always cleanup. Builtin command argv is enough; no generic helper needed. Eleven native cases passed. |
| `shared-base-jobs.yml`, `shared-rhel-guest.yml`, `deploy-tra.yml` | Certified Controller queries/launch/wait/update; explicit target/form/source/import checks; single saved guest; failure stops sequence. | Retain, 9: uses native supported APIs/modules, no ad hoc transport/framework. Core2.20 syntax/source tests are not actual Controller RBAC/form acceptance. |
| `aap-infra.yml`, lifecycle DNS tasks | HTTPS GoDaddy v3 queries and exact record updates/restores; bounded provider IDs; credential headers; protected output. | Retain URI, 8: recorded absence of selected native/certified GoDaddy v3 operation; do not replace with an unverified module name. Actual provider version/current capability confirmation remains open. |
| `zabbix-config.yml`, functional-test, Claude recovery URI tasks | Bootstrap/readiness/login/trigger polling through Zabbix; community modules handle supported object operations; verified monitoring result is required. | Retain existing split pending dependency validation, 8. Certified vendor alternative exists but lacks the full item/trigger/media/user/action/token surface described below. A custom polling helper is unnecessary. |
| `aap-infra.yml` certbot/nginx/update-ca-trust; lifecycle certbot/nginx | Existing named ACME lineage, config validation, public checks/CA extract; guarded certificate reversal preserves later consumers. | Retain, 8: system clients own these operations. A different ACME provider/PKI service would change ownership and architecture. Builtin command plus idempotence/identity guards is proportionate. |
| inject/restore/arm website commands | Atomic move of owned content; creates/removes guards; local SNI/host-specific TLS probe; nonce makes demo repeatable, intentionally changing on rearm. | Retain, 8: file module has no atomic move; copy/delete changes failure/data behavior. URI lacks curl's exact local resolve binding in this existing test. No general shell wrapper needed. |
| lifecycle-provider/capture-file/restore-file | virsh host UUID, stat SELinux context, rmdir only-empty directory; native modules parse XML/state and verify provenance. | Retain, 8: selected virt/stat/file modules do not return host UUID/context or guarantee nonrecursive empty removal. Never fake creation identity. Four XML methods lack lxml; hooks' old owner pointers remain outside current supported receipt mode. |
| `zabbix-legacy.yml` rclone/virsh nwfilter/qemu-img/virt-customize | Manual reference image overlay/filter/offline guest preparation; checksum/creates guards and final key cleanup. | Retain as explicitly excluded legacy source, 3: no active new prerequisite caller; obsolete owner paths are unsupported here. Do not revive it, infer current compatibility or delete it without its existing lifecycle decision. |
| Eight `tests/test_*.py` files (individual scope below) and temporary Controller lookup/action strings; `tests/browser_polling.test.js` | Generic fixtures run actual source task/render/parser boundaries, safe command substitutes and browser DOM/HTTP harness. Owned temp files; no AAP/model/managed-host access. Python AST and JS syntax checks passed. | Retain, 7: native YAML tests alone cannot emulate browser concurrency or safely prove Controller/process failure boundaries. No production plugin or new framework. One process boundary regression was added for a reproduced defect. |

### Test helper scopes

All eight Python helpers are test-only, necessity 7/10, and retain stdlib/PyYAML
plus the existing native Ansible runtime. None should be copied into deployed
plugins. The following differences matter when interpreting their results.

| File | Actual behavior and boundary |
| --- | --- |
| `tests/test_autodeploy_inventory.py` | Select real native reader/guard tasks; generic owner inventory and missing/wrong-owner inputs; no host connection. |
| `tests/test_claude_layout.py` | Native Templar path/profile checks; safe local process replaces only Claude execution for actual parser/final-guard outcomes. No model or credential. |
| `tests/test_infra_lifecycle.py` | Native file/XML/DNS/lineage/provenance fixtures; owned temporary data and a local fake HTTP endpoint; no provider. Four XML methods lack their dependency, explicitly incomplete. |
| `tests/test_infrastructure_entry.py` | Fake archive transfer supplies generic tarballs; real unpack, synthetic Vault, input guards, private files, child argv and cleanup; safe local child. |
| `tests/test_shared_vm_jobs.py` | Temporary Controller lookup/action substitutes supply source/form/host responses and record calls; native selection/alias setup/import/failure guards run. No Controller access. |
| `tests/test_tra_deployment.py` | Native runtime control with fake job launch/wait/lookup; target binding, order, cancellation and single CCNG launch; no real jobs. |
| `tests/test_website_disable_cleanup.py` | Execute actual selected include removal against temporary files; repeats and adjacent resources; no nginx or website. |
| `tests/test_zabbix_appliance_bootstrap.py` | Render actual raw shell and check syntax; limited printf/password-store test doubles verify quoting, login transition and stable hash; no account or shadow access. |

Private source metadata separately confirms three active guest roles; two stages
(`usecase-infra` and `aap-content`), twelve present Controller JTs, one absent
marker, one app workflow, two projects, two inventories and one inventory source.
It declares eight Controller credentials and three credential types, plus EDA
credentials/project/event stream/decision environment and one enabled activation.
No schedule is declared. These are source counts, not deployed-object evidence.
The legacy manual appliance definition is outside these active guest counts.
Actual configured capacity remains private; final appliance disk use is unknown.


The certified [vendor Zabbix catalog entry](https://catalog.redhat.com/en/software/collection/zabbix/zabbix)
was checked. Its rendered page identified certified 1.4.0; a search index also
listed 1.4.2, so the exact currently available PAH-certified version is not assumed.
Vendor tag v1.4.0 resolves to `6f3e8194e4ce35f816fe3f0bad127ed908bb13d4`.
Its [README](https://github.com/zabbix/ansible-collection/blob/6f3e8194e4ce35f816fe3f0bad127ed908bb13d4/README.md)
lists agent/host roles and hostgroup/host/proxy/proxy-group modules, tested against
core2.16–2.18. Vendor main advertises later cores, but main is not that certified
release. This does not replace the required item, trigger, authenticated media,
action, user/group and token functions used here. Switching a subset leaves the
community dependency and adds interfaces to test. Retain the current native
agent plus community API implementation for this bounded draft; verify exact
available certified version/core support before final dependency disposition.
Do not claim that no certified Zabbix collection exists.

The existing requirement manifest identifies exact Controller, EDA, POSIX and
RHEL System Roles pins, plus documented community Podman/libvirt/Zabbix/general
capability choices. Certification is not inferred from a namespace or Hub
presence. Existing project certification records support the initial choices;
actual selected EE/PAH archive availability and compatibility remain unverified.
No collection or tool was installed by this review.

## Tools, completed checks and missing evidence

| Check | Actual evidence and limit |
| --- | --- |
| Earlier focused integration | 30 native source cases passed on the 2.9.0 integration boundary: entry11, owner4, shared9, TRA6. Strict offline lint passed16 traversed files. These are retained historical source checks, not a full2.9.1 acceptance run. |
| Process repair regression | Four Claude layout/result methods passed in6.129s, including five native process/JSON/recovery combinations. Red run first reproduced two false successes. No model/API calls. Focused strict lint passed the one changed runtime file. |
| Whole-project strict lint | `ansible-lint --offline --profile production --strict`: 55files processed/64encountered; failed resolution of community.zabbix.zabbix_token and zabbix_group. Missing installed content is an incomplete check, not proof either module is invalid. No exclusion/blanket ignore introduced. |
| Python/JS source checks | Eight Python files parsed with ast.parse; native node --check passed webhook, JS harness and extracted browser script. No package install. Syntax is not functionality. |
| Legacy lifecycle tests | Fourteen methods passed; two updated selection/order methods passed. Four unchanged XML/provider methods remain unverified because lxml is absent. No unsafe dependency workaround. |
| Local tools | Existing tool env: ansible-core2.20.12, ansible-lint26.11.1, Python3.12.14, PyYAML6.0.5, cryptography51.0.1. System lint6.22.2 differs; it is not substituted for the current tool baseline. |
| Deprecations | Existing cryptography DSA notices occur in the local Ansible tool environment. They were not hidden. Actual selected target EE deprecations and resolution are unknown; unresolved relevant deprecations block acceptance. |
| APME | No apme executable on inspected PATH; no apme/apme-engine distribution in system or existing tool Python. No installed review service was assumed. Native, OPA, Ansible, Gitleaks, Collection Health and Dependency Audit completion/version/policy/health records are all unavailable. |
| Other available tools | ansible-navigator, ansible-builder and node22.23.1 are on PATH. This does not prove a usable matching container runtime/image. OPA, Gitleaks, detect-secrets, pytest, ruff and pylint were not on the inspected PATH. No tools installed. |
| Actual AAP runtime | Bounded MCP source metadata showed an older AIOps project/interface, not current AIOps Self-Healing. Generic EE labels/tags did not establish the target immutable image, core, Python or collection runtime. No job was launched for inspection. |
| Security/CIS/supply chain | No selected CIS profile/control assessment, current full history secret scan, actual RBAC check, image scan/SBOM or Python audit was completed. No host compliance or vulnerability-clean claim. |
| Full AAP functionality | Not authorized/run. Existing website functional-test and historical results do not prove complete current-Base provisioning, AI recovery, CCNG/browser or repeat acceptance. |

## Proportionate deviations and conflicts

- Retain stable repo/AAP/playbook names, native dot access for fixed safe keys,
  imperative Git subjects, stdlib unittest and small project task files instead
  of introducing collections/roles/plugins solely for convention. Benefit of
  broad conversion is mostly cosmetic; effort and regression risk touch public,
  private and AAP callers. Exact effort is unknown. Revisit on an actual interface
  problem or a separately approved reusable library extraction.
- Preserve required explanatory comments despite the upstream preference to
  minimize comments; the authoritative policy explicitly requires reasons and
  linked justifications. Do not remove context to meet a style preference.
- Use supported core semantics rather than EL7/Jinja2.7 restrictions. Local
  current-core results do not establish the yet-unidentified target EE.
- Owner-approved direct source publication and demo main references do not imply
  production promotion acceptance. Do not add PR enforcement, an enterprise
  environment matrix, rotation or new services without the applicable decision.
- User-approved private non-secret configuration may stay plain in its private
  owner repository; secret values remain Vault encrypted. Never publish protected
  settings or use this exception for passwords/keys.
- The current prerequisite intentionally launches requested infrastructure after
  CaC. This is the user's explicit use-case deployment requirement, not an
  unrequested side effect of a generic configuration import. Runtime TRA remains
  later. Enabled EDA state is declared, but a real test must account for it.
- Source review cannot accept the SSH trust override as a harmless cosmetic
  deviation without evidence. It remains separate from the already approved
  appliance administration and native Claude permission boundaries.

## Smallest proposed final AIOps acceptance scope — not authorization

Use one explicitly selected isolated target AAP and the existing three guest
roles: monitoring appliance, test server and later automation/TRA guest. No
second concurrent AAP deployment of the same saved identities. Numeric CPU/RAM/
disk requirements remain in private evidence; the appliance's final disk size
is image-derived and not declared in the inspected configuration. Actual free
capacity and exact image storage must be checked before approval; this source
review made no host-capacity claim.

1. Establish the exact target/owner, protected profile and source/EE revisions.
   Verify the matching Base forms, current PAH dependencies, API/RBAC and trusted
   connections. Preserve other AAPs, guests, snapshots, DNS and active work.
2. Start from the agreed clean or reconciled state through the normal Base use
   case deployer. Confirm prerequisite CaC → automatic target-local infra success
   → content/EDA creation. Record actual completed child IDs/names and timings.
3. Check exact saved identities, common RHEL readiness/subscription and vendor
   appliance administration. Full initial infra must not create TRA. Verify DNS,
   TLS and authenticated frontends. Health probes alone are insufficient.
4. Run existing AIOps - Deploy and test. Confirm native sync/agent/website/Zabbix,
   later narrow TRA provisioning and CA/hosts preparation, Claude/MCP handshake,
   then one owning CCNG installation and the existing website functional test.
5. The website test must complete two actual outage/recovery/rearm rounds through
   browser/nginx → AAP → Zabbix → EDA, plus Disable/delayed Arm preservation.
   Confirm the audience-visible state and no unrelated event/job launch.
6. In an authorized agent-down scenario, deliberately stop or remove only the
   test agent as agreed. Claude receives the alarm only, diagnoses through its
   existing read-only tools, chooses an existing AAP repair, completes with zero
   exit/non-error JSON and verified Zabbix recovery. No hinted remediation,
   permission bypass, model change or CloudCLI retirement is implicit.
7. Repeat normal CaC/infra and the narrow TRA path on the same saved identities.
   Verify state/UUID/data preservation, no duplicate guests/CCNG job, correct
   current credentials/inventory/labels and successful functional behavior.
   Explain intentional nonce/token/job changes instead of demanding a misleading
   global changed=0 count from a functional demo test.
8. Confirm CCNG supported login/session/browser integration and preservation of
   current native model/permission/session behavior. Do not declare CloudCLI
   retirement or deployment reversal accepted; those have separate holds.

Before launch, root/user must settle target/test-window and interference scope,
actual capacity/storage, exact EE/PAH/tool baseline and required access. Missing
APME/collection/lxml capabilities need the existing installation/setup decision;
this document grants none. Select the applicable security benchmark scope or
record an explicit bounded exception. The SSH trust disposition needs source
provenance and an informed decision. Record protected acceptance evidence only
in its private owner repository. No Code_Review success report may be created
until required findings, restarted checks and final full AAP acceptance pass.

## Next review actions and optional improvements

Resolve real functional/security blockers before cosmetics. No custom runtime
Ansible module or collection is currently justified: existing native calls,
certified content and small documented system boundaries suffice. A proposal to
replace only a few Zabbix functions must demonstrate a net benefit while the
remaining community API surface still exists. Do not copy upstream collections
or introduce a helper framework to make a source checklist appear complete.

The scoped webhook and command/raw rationale-link batch is complete in 2.9.2. Keep
stable naming and working app code. A full Pages/pipeline setup needs a concrete
owner decision; a small source diagram/overview is the simplest discussion aid.
APME deployment, missing local dependencies and actual target security/runtime
checks are setup/acceptance gaps, not permission to install or change controls.
After any accepted fix batch, run its meaningful functionality checks and restart
the complete review procedure on that corrected revision. Acceptance must end
with the actual full AAP workflow and its user-visible functional results.
