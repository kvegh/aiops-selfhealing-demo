"""Exercise owning native receipt/reversal tasks against private local fixtures.

No hypervisor, DNS provider, certificate client or AAP is contacted. Python
builds fixture data; actual builtin tasks perform capture, guards and reversal.
Justification: ../README.md#deployment-only-infrastructure-reversal.
"""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import unittest

import yaml
from ansible.parsing.dataloader import DataLoader
from ansible.template import Templar, trust_as_template


ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "playbooks/tasks"
CANARY = "synthetic-private-auth-canary"
PROVIDER_UUID = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"


class InfrastructureLifecycleTests(unittest.TestCase):
    def run_tasks(self, make_fixture):
        runner = shutil.which("ansible-playbook")
        self.assertIsNotNone(runner, "Use the existing target Ansible EE")
        with tempfile.TemporaryDirectory(prefix="aiops-lifecycle-") as temporary:
            directory = Path(temporary)
            variables, tasks, result_paths = make_fixture(directory)
            variables.setdefault("aiops_lifecycle_previous", {})
            variables.setdefault("aiops_lifecycle_target_host", "hypervisor")
            playbook = directory / "fixture.yml"
            playbook.write_text(yaml.safe_dump([{
                "hosts": "localhost", "connection": "local", "gather_facts": False,
                "no_log": True, "vars": variables, "tasks": tasks,
            }]))
            environment = dict(os.environ, ANSIBLE_NOCOLOR="1",
                               ANSIBLE_LOCAL_TEMP=str(directory / "ansible-local"),
                               ANSIBLE_REMOTE_TEMP=str(directory / "ansible-remote"))
            result = subprocess.run([runner, "-i", "localhost,", str(playbook), "-v"],
                                    capture_output=True, text=True, env=environment, timeout=90)
            output = result.stdout + result.stderr
            self.assertNotIn(CANARY, output)
            files = {str(path): path.read_text() if path.is_file() else None for path in result_paths}
            return result.returncode, output, files

    @staticmethod
    def capture(phase):
        return {"ansible.builtin.include_tasks": str(TASKS / "lifecycle-capture-file.yml"),
                "vars": {"aiops_lifecycle_capture_phase": phase}}

    @staticmethod
    def remember():
        return {"ansible.builtin.set_fact": {"aiops_lifecycle_effect":
                "{{ aiops_lifecycle_file_effects[aiops_lifecycle_target.path] }}"}}

    @staticmethod
    def restore(change=False, verify=False):
        return {"ansible.builtin.include_tasks": str(TASKS / "lifecycle-restore-file.yml"),
                "vars": {"aiops_lifecycle_restore": change, "aiops_lifecycle_verify": verify}}

    @staticmethod
    def certificate_native(directory, configurations, dumped=None):
        """Replace only nginx's native read boundary with exact local dump bytes."""
        output = directory / "nginx-output"
        for path, content in configurations.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
        output.write_text(dumped if dumped is not None else ''.join(
            '# configuration file ' + str(path) + ':\n' + content + '\n'
            for path, content in configurations.items()))
        native = yaml.safe_load((TASKS / "lifecycle-restore-certificate.yml").read_text())
        for task in native:
            if task.get("ansible.builtin.command", {}).get("argv") == ["nginx", "-T"]:
                task["ansible.builtin.command"]["argv"] = ["cat", str(output)]
        return native

    def test_selected_file_capture_preflight_restore_and_repeat_preserve_neighbors(self):
        def fixture(directory):
            selected = directory / "selected.conf"
            neighbor = directory / "other.conf"
            selected.write_text(CANARY + "-original\n")
            selected.chmod(0o600)
            neighbor.write_text("unrelated\n")
            variables = {"aiops_lifecycle_target": {"path": str(selected), "kind": "file"}}
            tasks = [self.capture("before"),
                     {"ansible.builtin.copy": {"content": CANARY + "-applied\n",
                                               "dest": str(selected), "mode": "0644"}},
                     self.capture("applied"), self.remember(), self.restore(),
                     {"ansible.builtin.slurp": {"src": str(selected)}, "register": "observed"},
                     {"ansible.builtin.assert": {"that": "observed.content | b64decode == applied"},
                      "vars": {"applied": CANARY + "-applied\n"}},
                     self.restore(change=True), self.restore(verify=True), self.restore(change=True)]
            return variables, tasks, [selected, neighbor]
        code, output, files = self.run_tasks(fixture)
        self.assertEqual(code, 0, output)
        self.assertIn(CANARY + "-original\n", files.values())
        self.assertIn("unrelated\n", files.values())

    def test_later_file_edit_blocks_without_overwriting_it(self):
        def fixture(directory):
            selected = directory / "selected.conf"
            selected.write_text("before\n")
            variables = {"aiops_lifecycle_target": {"path": str(selected), "kind": "file"}}
            tasks = [self.capture("before"),
                     {"ansible.builtin.copy": {"content": "applied\n", "dest": str(selected)}},
                     self.capture("applied"), self.remember(),
                     {"ansible.builtin.copy": {"content": "later-valid-change\n", "dest": str(selected)}},
                     self.restore(change=True)]
            return variables, tasks, [selected]
        code, _output, files = self.run_tasks(fixture)
        self.assertNotEqual(code, 0)
        self.assertEqual(list(files.values()), ["later-valid-change\n"])

    def test_selected_hosts_line_restoration_preserves_later_unrelated_lines(self):
        def fixture(directory):
            selected = directory / "hosts"
            selected.write_text("192.0.2.10 selected.example\n127.0.0.1 localhost\n")
            variables = {"aiops_lifecycle_target": {"path": str(selected), "kind": "line",
                                                    "pattern": r"\sselected\.example$"}}
            tasks = [self.capture("before"),
                     {"ansible.builtin.assert": {"that": "aiops_lifecycle_current_path.lines | length == 1"}},
                     {"ansible.builtin.lineinfile": {"path": str(selected),
                         "regexp": r"\sselected\.example$", "line": "192.0.2.11 selected.example"}},
                     self.capture("applied"), self.remember(),
                     {"ansible.builtin.lineinfile": {"path": str(selected), "line": "192.0.2.12 later.example"}},
                     self.restore(change=True), self.restore(verify=True)]
            return variables, tasks, [selected]
        code, output, files = self.run_tasks(fixture)
        self.assertEqual(code, 0, output)
        body = next(iter(files.values()))
        self.assertIn("192.0.2.10 selected.example", body)
        self.assertIn("192.0.2.12 later.example", body)
        self.assertNotIn("192.0.2.11 selected.example", body)

    def test_runtime_children_keep_a_new_directory_and_are_never_recursively_removed(self):
        def fixture(directory):
            selected = directory / "site"
            runtime = selected / "runtime-created.txt"
            variables = {"aiops_lifecycle_target": {"path": str(selected), "kind": "directory"}}
            tasks = [self.capture("before"),
                     {"ansible.builtin.file": {"path": str(selected), "state": "directory", "mode": "0755"}},
                     self.capture("applied"), self.remember(),
                     {"ansible.builtin.copy": {"content": "runtime-data\n", "dest": str(runtime)}},
                     self.restore(change=True), self.restore(verify=True)]
            return variables, tasks, [runtime]
        code, output, files = self.run_tasks(fixture)
        self.assertEqual(code, 0, output)
        self.assertEqual(list(files.values()), ["runtime-data\n"])

    def test_actual_provisioning_expression_excludes_runtime_tra(self):
        plays = yaml.safe_load((ROOT / "playbooks/aap-infra.yml").read_text())
        create = next(play for play in plays if play.get("name") == "Create the RHEL VMs on the hypervisor")
        role = next(task for task in create["tasks"] if task.get("ansible.builtin.include_role", {}).get("name") == "rhel_vm")
        variables = {"infra": {"aiops_tra_vm_name": "runtime-tra", "aiops_infra_rhel_vms": [
            {"name": "runtime-tra"}, {"name": "deployment-testserver"}]}}
        rendered = Templar(loader=DataLoader(), variables=variables).template(
            trust_as_template(role["vars"]["rhel_vm_list"]))
        self.assertEqual(rendered, [{"name": "deployment-testserver"}])

    def test_receipt_requires_complete_prior_provenance_and_unknown_appliance_guard_precedes_creation(self):
        initialize = yaml.safe_load((TASKS / "lifecycle-initialize.yml").read_text())
        self.assertTrue(any("Refuse incomplete prior provenance" in task.get("name", "") for task in initialize))
        plays = yaml.safe_load((ROOT / "playbooks/aap-infra.yml").read_text())
        baseline = next(index for index, play in enumerate(plays) if play.get("name") == "Capture deployment baselines before changing the hypervisor")
        creation = next(index for index, play in enumerate(plays) if play.get("name") == "Create the RHEL VMs on the hypervisor")
        self.assertLess(baseline, creation)
        self.assertIn("Refuse unknown preexisting appliance", str(plays[baseline]))

    def test_exact_dns_restore_repeat_and_later_edit_guard(self):
        original = {"recordId": "fixture-id", "name": "demo", "type": "A", "data": "192.0.2.10", "ttl": 600}
        applied = {**original, "data": "192.0.2.11"}
        state = {"records": [applied.copy()], "mutations": []}

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def reply(self, body):
                content = json.dumps(body).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                self.wfile.write(content)

            def do_GET(self):
                self.reply({"items": [{**record, "providerUpdatedAt": "volatile-provider-metadata"}
                                      for record in state["records"]]})

            def do_PUT(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                state["mutations"].append(("PUT", self.path))
                state["records"] = [{"recordId": "fixture-id", **body}]
                self.reply({})

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            for drift in (False, True):
                state["records"] = [{**applied, "data": "192.0.2.12"} if drift else applied.copy()]
                state["mutations"] = []

                def fixture(directory):
                    native = yaml.safe_load((TASKS / "lifecycle-restore-dns.yml").read_text())
                    for task in native:
                        if "ansible.builtin.uri" in task:
                            uri = task["ansible.builtin.uri"]
                            uri["url"] = uri["url"].replace("{{ dns_api }}", f"http://127.0.0.1:{server.server_port}/records")
                            uri["use_proxy"] = False
                    selected = directory / "dns-tasks.yml"
                    selected.write_text(yaml.safe_dump(native))
                    variables = {"autodeploy_vault": {"vaulted_controller_credentials_godaddy_dns_api_token": CANARY},
                        "aiops_lifecycle_effect": {"kind": "dns", "identity": "demo", "zone": "example.invalid",
                                                   "before": [original], "applied": [applied]}}
                    tasks = [{"ansible.builtin.include_tasks": str(selected),
                              "vars": {"aiops_lifecycle_expected_phase": phase}}
                             for phase in ("preflight", "after_retire", "verify", "after_retire")]
                    return variables, tasks, []
                code, output, _files = self.run_tasks(fixture)
                if drift:
                    self.assertNotEqual(code, 0)
                    self.assertEqual(state["mutations"], [])
                    self.assertEqual(state["records"][0]["data"], "192.0.2.12")
                else:
                    self.assertEqual(code, 0, output)
                    self.assertEqual(state["records"], [original])
                    self.assertEqual(state["mutations"], [("PUT", "/records/fixture-id")])
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)

    def test_receipt_aggregation_preserves_prior_scope_and_created_identity(self):
        def fixture(directory):
            for name in ("preflight", "before-retire", "after-retire", "verify"):
                filename = f"lifecycle-{name}.yml"
                (directory / filename).write_bytes((ROOT / "playbooks" / filename).read_bytes())
            receipt = directory / "receipt.json"
            variables = {
                "usecase_infra_receipt_file": str(receipt), "aiops_lifecycle_complete": True,
                "aiops_tra_vm_name": "runtime-tra", "aiops_infra_rhel_vms": [{"name": "runtime-tra", "ip": "192.0.2.20"}],
                "aiops_infra_image_dir": str(directory / "shared-images"),
                "aiops_lifecycle_previous": {"external_effects": [{"kind": "dns", "identity": "earlier", "before": [], "applied": []}],
                    "referenced_vms": [{"name": "earlier-created", "uuid": "earlier-id", "provider_uuid": PROVIDER_UUID}]},
                "aiops_lifecycle_created_vms": [{"name": "earlier-created", "uuid": "earlier-id", "provider_uuid": PROVIDER_UUID}],
                "aiops_lifecycle_dns_effects": [],
            }
            tasks = [
                {"ansible.builtin.add_host": {"name": "hypervisor", "aiops_lifecycle_file_effects": {},
                    "aiops_lifecycle_provider_uuid": PROVIDER_UUID,
                    "aiops_lifecycle_new_vm_receipts": [{"name": "new-created", "uuid": "new-id", "provider_uuid": PROVIDER_UUID}],
                    "aiops_lifecycle_new_vm_references": [{"name": "new-created", "uuid": "new-id", "provider_uuid": PROVIDER_UUID}]}},
                {"ansible.builtin.include_tasks": str(TASKS / "lifecycle-write-receipt.yml")},
            ]
            return variables, tasks, [receipt]
        code, output, files = self.run_tasks(fixture)
        self.assertEqual(code, 0, output)
        receipt = json.loads(next(iter(files.values())))
        self.assertTrue(receipt["complete"])
        self.assertEqual({vm["name"] for vm in receipt["created_vms"]}, {"earlier-created", "new-created"})
        self.assertTrue(any(effect["identity"] == "earlier" for effect in receipt["external_effects"]))
        self.assertTrue(any(effect["kind"] == "retained_shared" and effect["shared_by"] == ["base"] for effect in receipt["external_effects"]))
        self.assertEqual(set(receipt["hooks"]), {"preflight", "before_retire", "after_retire", "verify"})

    def test_native_xml_receipt_uses_actual_created_uuid_disk_and_nic(self):
        def fixture(directory):
            receipt = directory / "receipt.json"
            disk = str(directory / "new-created.qcow2")
            domain = f"""<domain><name>new-created</name><uuid>11111111-2222-3333-4444-555555555555</uuid><devices>
<disk device='disk'><source file='{disk}'/></disk>
<interface type='network'><mac address='52:54:00:12:34:56'/><source network='fixture-network'/></interface>
</devices></domain>"""
            native = yaml.safe_load((TASKS / "lifecycle-capture-vm.yml").read_text())
            native[0] = {"name": "Supply the owned domain-XML boundary fixture",
                         "ansible.builtin.set_fact": {"aiops_lifecycle_domain": {"get_xml": domain}}}
            variables = {"infra": {"aiops_infra_vm_dir": str(directory), "aiops_infra_network": "fixture-network",
                                    "aiops_lifecycle_previous": {}, "usecase_infra_receipt_file": str(receipt)},
                         "aiops_lifecycle_provider_uuid": PROVIDER_UUID,
                         "aiops_lifecycle_created_by_this_run": True,
                         "aiops_lifecycle_vm": {"name": "new-created", "os": "rhel", "ip": "192.0.2.21", "mac": "52:54:00:12:34:56"}}
            return variables, native, [receipt]
        code, output, files = self.run_tasks(fixture)
        self.assertEqual(code, 0, output)
        receipt = json.loads(next(iter(files.values())))
        self.assertFalse(receipt["complete"])
        self.assertEqual(receipt["created_vms"][0]["uuid"], "11111111-2222-3333-4444-555555555555")
        self.assertEqual(receipt["created_vms"][0]["inventory_hosts"], [])
        self.assertEqual(receipt["provider_uuid"], PROVIDER_UUID)
        self.assertEqual(receipt["created_vms"][0]["provider_uuid"], PROVIDER_UUID)
        self.assertEqual(receipt["referenced_vms"], receipt["created_vms"])

    def test_native_domain_uuid_rejects_nil_or_malformed_before_receipt_publication(self):
        for identifier in ("00000000-0000-0000-0000-000000000000", "malformed"):
            with self.subTest(identifier=identifier):
                def fixture(directory):
                    receipt = directory / "receipt.json"
                    domain = f"""<domain><uuid>{identifier}</uuid><devices><disk device='disk'>
<source file='{directory}/created.qcow2'/></disk><interface type='network'><mac address='52:54:00:12:34:56'/>
<source network='fixture-network'/></interface></devices></domain>"""
                    tasks = yaml.safe_load((TASKS / "lifecycle-capture-vm.yml").read_text())
                    tasks[0] = {"ansible.builtin.set_fact": {"aiops_lifecycle_domain": {"get_xml": domain}}}
                    variables = {"infra": {"aiops_infra_vm_dir": str(directory), "aiops_infra_network": "fixture-network",
                        "aiops_lifecycle_previous": {}, "usecase_infra_receipt_file": str(receipt)},
                        "aiops_lifecycle_provider_uuid": PROVIDER_UUID, "aiops_lifecycle_created_by_this_run": True,
                        "aiops_lifecycle_vm": {"name": "created", "os": "rhel", "ip": "192.0.2.21", "mac": "52:54:00:12:34:56"}}
                    return variables, tasks, [receipt]
                code, _output, files = self.run_tasks(fixture)
                self.assertNotEqual(code, 0)
                self.assertIsNone(next(iter(files.values())))

    def test_native_provider_uuid_rejects_foreign_or_missing_creation_identity(self):
        for previous_provider in (PROVIDER_UUID, "ffffffff-bbbb-cccc-dddd-eeeeeeeeeeee", ""):
            with self.subTest(previous_provider=previous_provider):
                def fixture(directory):
                    receipt = directory / "receipt.json"
                    receipt.write_text(json.dumps({"complete": False, "created_vms": [], "referenced_vms": []}))
                    tasks = yaml.safe_load((TASKS / "lifecycle-provider.yml").read_text())
                    tasks[0] = {"ansible.builtin.set_fact": {"aiops_lifecycle_capabilities": {
                        "stdout": f"<capabilities><host><uuid>{PROVIDER_UUID.upper()}</uuid></host></capabilities>"}}}
                    variables = {"infra": {"usecase_infra_receipt_file": str(receipt), "aiops_lifecycle_previous": {
                        "created_vms": [{"provider_uuid": previous_provider}]}}}
                    return variables, tasks, [receipt]
                code, output, files = self.run_tasks(fixture)
                self.assertEqual(code == 0, previous_provider == PROVIDER_UUID, output)
                record = json.loads(next(iter(files.values())))
                self.assertFalse(record["complete"])
                if code == 0:
                    self.assertEqual(record["provider_uuid"], PROVIDER_UUID)
                else:
                    self.assertNotIn("provider_uuid", record)

    def test_owned_reference_requires_exact_prior_provider_domain_and_name(self):
        cases = [(None, False), ({}, True), ({"provider_uuid": "ffffffff-bbbb-cccc-dddd-eeeeeeeeeeee"}, False),
                 ({"uuid": "11111111-2222-3333-4444-666666666666"}, False), ({"name": "unrelated"}, False)]
        for changed, expected_owned in cases:
            with self.subTest(changed=changed):
                def fixture(directory):
                    receipt = directory / "receipt.json"
                    proof = {"created_by_deploy_usecase": True, "provider_uuid": PROVIDER_UUID,
                        "uuid": "11111111-2222-3333-4444-555555555555", "name": "reused", "os": "rhel",
                        "ip": "192.0.2.21", "disks": [str(directory / "reused.qcow2")],
                        "nics": [{"network": "fixture-network", "mac": "52:54:00:12:34:56", "ip": "192.0.2.21"}],
                        "inventory_hosts": []}
                    prior = {"created_vms": [] if changed is None else [{**proof, **changed}]}
                    domain = f"""<domain><uuid>{proof['uuid']}</uuid><devices><disk device='disk'>
<source file='{proof['disks'][0]}'/></disk><interface type='network'><mac address='52:54:00:12:34:56'/>
<source network='fixture-network'/></interface></devices></domain>"""
                    tasks = yaml.safe_load((TASKS / "lifecycle-capture-vm.yml").read_text())
                    tasks[0] = {"ansible.builtin.set_fact": {"aiops_lifecycle_domain": {"get_xml": domain}}}
                    variables = {"infra": {"aiops_infra_vm_dir": str(directory), "aiops_infra_network": "fixture-network",
                        "aiops_lifecycle_previous": prior, "usecase_infra_receipt_file": str(receipt)},
                        "aiops_lifecycle_provider_uuid": PROVIDER_UUID,
                        "aiops_lifecycle_vm": {"name": "reused", "os": "rhel", "ip": "192.0.2.21", "mac": "52:54:00:12:34:56"}}
                    return variables, tasks, [receipt]
                code, output, files = self.run_tasks(fixture)
                self.assertEqual(code, 0, output)
                record = json.loads(next(iter(files.values())))
                self.assertEqual(record["referenced_vms"][0]["created_by_deploy_usecase"], expected_owned)
                self.assertEqual(len(record["created_vms"]), int(changed is not None))

    def test_complete_receipt_refuses_creation_without_matching_reference(self):
        gate = next(task for task in yaml.safe_load((TASKS / "lifecycle-write-receipt.yml").read_text())
                    if task.get("name") == "Require exact reference membership for every retained creation proof")
        def fixture(directory):
            marker = directory / "complete"
            variables = {"aiops_lifecycle_complete": True,
                "aiops_lifecycle_created_vms": [{"name": "new-created", "uuid": "owned-uuid", "provider_uuid": PROVIDER_UUID}],
                "aiops_lifecycle_referenced_vms": [{"name": "new-created", "uuid": "other-uuid", "provider_uuid": PROVIDER_UUID}]}
            tasks = [{"ansible.builtin.add_host": {"name": "hypervisor", "aiops_lifecycle_provider_uuid": PROVIDER_UUID}},
                gate, {"ansible.builtin.copy": {"content": "wrong", "dest": str(marker)}}]
            return variables, tasks, [marker]
        code, _output, files = self.run_tasks(fixture)
        self.assertNotEqual(code, 0)
        self.assertIsNone(next(iter(files.values())))

    def test_selected_reused_vm_reference_cannot_grant_creation_provenance(self):
        def fixture(directory):
            receipt = directory / "receipt.json"
            disk = str(directory / "reused.qcow2")
            domain = f"""<domain><uuid>11111111-2222-3333-4444-555555555555</uuid><devices>
<disk device='disk'><source file='{disk}'/></disk><interface type='network'>
<mac address='52:54:00:12:34:56'/><source network='fixture-network'/></interface></devices></domain>"""
            native = yaml.safe_load((TASKS / "lifecycle-capture-vm.yml").read_text())
            native[0] = {"ansible.builtin.set_fact": {"aiops_lifecycle_domain": {"get_xml": domain}}}
            foreign = {"provider_uuid": "ffffffff-bbbb-cccc-dddd-eeeeeeeeeeee",
                       "uuid": "11111111-2222-3333-4444-555555555555"}
            variables = {"infra": {"aiops_infra_vm_dir": str(directory), "aiops_infra_network": "fixture-network",
                "aiops_lifecycle_previous": {"referenced_vms": [foreign], "preserved_metadata": "earliest",
                    "external_effects": [{"kind": "dns", "identity": "earlier", "before": [], "applied": []}]},
                "usecase_infra_receipt_file": str(receipt)},
                "aiops_lifecycle_provider_uuid": PROVIDER_UUID, "aiops_lifecycle_created_by_this_run": False,
                "aiops_lifecycle_vm": {"name": "reused", "os": "rhel", "ip": "192.0.2.21", "mac": "52:54:00:12:34:56"}}
            return variables, native, [receipt]
        code, output, files = self.run_tasks(fixture)
        self.assertEqual(code, 0, output)
        receipt = json.loads(next(iter(files.values())))
        self.assertFalse(receipt["complete"])
        self.assertEqual(receipt["created_vms"], [])
        self.assertEqual(len(receipt["referenced_vms"]), 2)
        self.assertEqual(receipt["preserved_metadata"], "earliest")
        self.assertEqual(receipt["external_effects"][0]["identity"], "earlier")
        current = next(vm for vm in receipt["referenced_vms"] if vm["provider_uuid"] == PROVIDER_UUID)
        self.assertFalse(current["created_by_deploy_usecase"])
        self.assertEqual(current["name"], "reused")

    def test_certificate_preflight_preserves_later_lineage_children_without_writing(self):
        for later_child in (False, True):
            with self.subTest(later_child=later_child):
                def fixture(directory):
                    lineage = directory / "owned-lineage"
                    lineage.mkdir()
                    certificate = lineage / "cert.pem"
                    certificate.write_text(CANARY)
                    variables = {"aiops_lifecycle_expected_phase": "preflight"}
                    tasks = [
                        {"ansible.builtin.stat": {"path": str(certificate), "checksum_algorithm": "sha256"},
                         "register": "fixture_certificate"},
                        {"ansible.builtin.set_fact": {"aiops_lifecycle_effect": {
                            "kind": "certificate", "identity": "fixture.example", "directories": [str(lineage)],
                            "applied": "{{ [fixture_certificate.stat] }}", "before": {"exists": False}}}},
                    ]
                    paths = [certificate]
                    if later_child:
                        child = lineage / "later-private-key.pem"
                        tasks.append({"ansible.builtin.copy": {"content": "later-runtime-material", "dest": str(child)}})
                        paths.append(child)
                    native = self.certificate_native(directory, {directory / "nginx.conf": "events {}\n"})
                    tasks.extend(native)
                    return variables, tasks, paths
                code, output, files = self.run_tasks(fixture)
                if later_child:
                    self.assertNotEqual(code, 0)
                    self.assertIn("later-runtime-material", files.values())
                else:
                    self.assertEqual(code, 0, output)
                self.assertIn(CANARY, files.values())

    def test_native_certificate_capture_records_complete_named_lineage_without_private_bytes(self):
        def fixture(directory):
            root = directory / "letsencrypt"
            name = "fixture.example"
            live = root / "live" / name
            archive = root / "archive" / name
            renewal = root / "renewal"
            live.mkdir(parents=True)
            archive.mkdir(parents=True)
            renewal.mkdir()
            for kind in ("cert", "chain", "fullchain", "privkey"):
                (archive / f"{kind}1.pem").write_text(CANARY + kind)
                (live / f"{kind}.pem").symlink_to(f"../../archive/{name}/{kind}1.pem")
            (renewal / f"{name}.conf").write_text("existing-account-reference")
            native = yaml.safe_load((TASKS / "lifecycle-capture-certificate.yml").read_text())

            def redirect(value):
                if isinstance(value, str):
                    return value.replace("/etc/letsencrypt", str(root))
                if isinstance(value, dict):
                    return {key: redirect(child) for key, child in value.items()}
                if isinstance(value, list):
                    return [redirect(child) for child in value]
                return value

            tasks = redirect(native) + [{"ansible.builtin.assert": {"that": [
                "aiops_lifecycle_certificate_effects | length == 1",
                "aiops_lifecycle_certificate_effects[0].applied | length == 9",
                "aiops_lifecycle_certificate_effects[0].before == {'exists': false}",
                "aiops_lifecycle_certificate_effects[0].applied | selectattr('islnk') | list | length == 4",
            ]}}]
            return {"aiops_lifecycle_certificate": {"item": name}}, tasks, []
        code, output, _files = self.run_tasks(fixture)
        self.assertEqual(code, 0, output)

    def test_later_nginx_certificate_consumer_blocks_before_certbot_deletion(self):
        def fixture(directory):
            lineage = directory / "owned-lineage"
            lineage.mkdir()
            certificate = lineage / "cert.pem"
            certificate.write_text(CANARY)
            native = self.certificate_native(directory, {directory / "foreign.conf":
                "ssl_certificate /etc/letsencrypt/live/fixture.example/fullchain.pem;\n"})
            variables = {"aiops_lifecycle_expected_phase": "after_retire"}
            tasks = [
                {"ansible.builtin.stat": {"path": str(certificate), "checksum_algorithm": "sha256"},
                 "register": "fixture_certificate"},
                {"ansible.builtin.set_fact": {"aiops_lifecycle_effect": {
                    "kind": "certificate", "identity": "fixture.example", "directories": [str(lineage)],
                    "applied": "{{ [fixture_certificate.stat] }}", "before": {"exists": False}}}},
            ] + native
            return variables, tasks, [certificate]
        code, output, files = self.run_tasks(fixture)
        self.assertNotEqual(code, 0)
        self.assertIn("Preserve a certificate still referenced", output)
        self.assertNotIn("TASK [Remove only an unchanged deployment-created certificate lineage]", output)
        self.assertEqual(list(files.values()), [CANARY])

    def test_certificate_preflight_allows_only_exact_unchanged_owned_nginx_paths(self):
        for foreign, phase in [(False, 'preflight'), (True, 'preflight'), (False, 'after_retire')]:
            with self.subTest(foreign=foreign, phase=phase):
                def fixture(directory):
                    lineage = directory / 'lineage'
                    lineage.mkdir()
                    certificate = lineage / 'cert.pem'
                    certificate.write_text(CANARY)
                    owned = directory / 'owned.conf'
                    body = 'ssl_certificate /etc/letsencrypt/live/fixture.example/fullchain.pem;\n'
                    configurations = {owned: body}
                    if foreign:
                        # Identical bytes under a neighboring path still have a foreign owner.
                        configurations[directory / 'owned.conf.foreign'] = body
                    native = self.certificate_native(directory, configurations)
                    variables = {'aiops_lifecycle_expected_phase': phase}
                    tasks = [
                        {'ansible.builtin.stat': {'path': str(certificate), 'checksum_algorithm': 'sha256'},
                         'register': 'fixture_certificate'},
                        {'ansible.builtin.stat': {'path': str(owned)}, 'register': 'fixture_config'},
                        {'ansible.builtin.slurp': {'src': str(owned)}, 'register': 'fixture_config_bytes'},
                        {'ansible.builtin.set_fact': {
                            'aiops_lifecycle_effect': {'kind': 'certificate', 'identity': 'fixture.example',
                                'directories': [str(lineage)], 'before': {'exists': False},
                                'applied': '{{ [fixture_certificate.stat] }}'},
                            'usecase_infra_receipt': {'external_effects': [{'kind': 'file', 'target': 'hypervisor',
                                'identity': str(owned), 'applied': '{{ fixture_config.stat | combine({"content": fixture_config_bytes.content}) }}'}]}}}
                    ] + native
                    return variables, tasks, [certificate, owned]
                code, output, files = self.run_tasks(fixture)
                if not foreign and phase == 'preflight':
                    self.assertEqual(code, 0, output)
                else:
                    self.assertNotEqual(code, 0)
                    self.assertIn('Preserve a certificate still referenced', output)
                    self.assertNotIn('TASK [Remove only an unchanged deployment-created certificate lineage]', output)
                self.assertIn(CANARY, files.values())

    def test_certificate_nginx_parser_refuses_counterfeit_or_incomplete_boundaries(self):
        for invalid in ['spoofed_header', 'truncated_output', 'unframed_output']:
            with self.subTest(invalid=invalid):
                def fixture(directory):
                    lineage = directory / 'lineage'
                    lineage.mkdir()
                    certificate = lineage / 'cert.pem'
                    certificate.write_text(CANARY)
                    owned, foreign = directory / 'owned.conf', directory / 'foreign.conf'
                    body = 'ssl_certificate /etc/letsencrypt/live/fixture.example/fullchain.pem;\n'
                    owned.write_text(body)
                    if invalid == 'spoofed_header':
                        content = '# configuration file ' + str(owned) + ':\n' + body
                        native = self.certificate_native(directory, {foreign: content})
                    elif invalid == 'truncated_output':
                        native = self.certificate_native(directory, {owned: body},
                            '# configuration file ' + str(owned) + ':\n' + body[:-1])
                    else:
                        native = self.certificate_native(directory, {owned: body}, body)
                    variables = {'aiops_lifecycle_expected_phase': 'preflight'}
                    tasks = [
                        {'ansible.builtin.stat': {'path': str(certificate), 'checksum_algorithm': 'sha256'},
                         'register': 'fixture_certificate'},
                        {'ansible.builtin.stat': {'path': str(owned)}, 'register': 'fixture_config'},
                        {'ansible.builtin.slurp': {'src': str(owned)}, 'register': 'fixture_config_bytes'},
                        {'ansible.builtin.set_fact': {
                            'aiops_lifecycle_effect': {'kind': 'certificate', 'identity': 'fixture.example',
                                'directories': [str(lineage)], 'before': {'exists': False},
                                'applied': '{{ [fixture_certificate.stat] }}'},
                            'usecase_infra_receipt': {'external_effects': [{'kind': 'file', 'target': 'hypervisor',
                                'identity': str(owned), 'applied': '{{ fixture_config.stat | combine({"content": fixture_config_bytes.content}) }}'}]}}}
                    ] + native
                    return variables, tasks, [certificate]
                code, output, files = self.run_tasks(fixture)
                self.assertNotEqual(code, 0)
                self.assertNotIn('TASK [Remove only an unchanged deployment-created certificate lineage]', output)
                self.assertEqual(list(files.values()), [CANARY])

    def test_certificate_reversed_repeat_allows_no_nginx_references_or_certificate_files(self):
        def fixture(directory):
            lineage = directory / 'lineage'
            lineage.mkdir()
            certificate = lineage / 'cert.pem'
            certificate.write_text(CANARY)
            native = self.certificate_native(directory, {directory / 'nginx.conf': 'events {}\n'})
            replay = directory / 'certificate-tasks.yml'
            replay.write_text(yaml.safe_dump(native, sort_keys=False))
            variables = {}
            tasks = [
                {'ansible.builtin.stat': {'path': str(certificate), 'checksum_algorithm': 'sha256'},
                 'register': 'fixture_certificate'},
                {'ansible.builtin.set_fact': {'aiops_lifecycle_effect': {
                    'kind': 'certificate', 'identity': 'fixture.example', 'directories': [str(lineage)],
                    'applied': '{{ [fixture_certificate.stat] }}', 'before': {'exists': False}}}},
                {'ansible.builtin.file': {'path': str(certificate), 'state': 'absent'}},
            ] + [{'ansible.builtin.include_tasks': str(replay), 'vars': {'aiops_lifecycle_expected_phase': phase}}
                 for phase in ['after_retire', 'verify']]
            return variables, tasks, [certificate]
        code, output, files = self.run_tasks(fixture)
        self.assertEqual(code, 0, output)
        self.assertEqual(list(files.values()), [None])


if __name__ == "__main__":
    unittest.main()
