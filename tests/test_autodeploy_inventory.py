"""Exercise the shared inventory readers with native Ansible and generic data.

Python selects the actual local reader tasks without running infrastructure or
contacting hosts. Reason/dependencies: README.md#shared-autodeploy-inventory.
"""

import copy
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import yaml


ROOT = Path(__file__).resolve().parents[1]


class AutoDeployInventoryTests(unittest.TestCase):
    def run_reader(self, filename, expected, missing=False, wrong_owner=False):
        play = yaml.safe_load((ROOT / "playbooks" / filename).read_text())[0]
        load_name = ("Require the selected AAP and its exact inventory owner"
                     if filename == "aap-infra.yml" else "Load the AutoDeploy inventory file")
        load = next(task for task in play["tasks"] if task.get("name") == load_name)
        name = ("Pick the shared values of the AutoDeploy inventory"
                if filename == "aap-infra.yml" else "Add the hypervisor")
        select = next(task for task in play["tasks"] if task.get("name") == name)
        with tempfile.TemporaryDirectory(prefix="aiops-inventory-test-") as temporary:
            work = Path(temporary)
            shared = {
                "net_internal": {"address": "192.0.2.10", "domain": "demo.invalid"},
                "dns_zone": "example.invalid", "dns_ttl": 600,
                "robot_expected_server_ip": "198.51.100.10",
                "host_web_edge_https_port": 443, "host_ssh_internal_port": 2222,
                "host_automation_user": "demo-agent",
                "host_authorized_keys": {"demo-agent": ["fixture-public-key"]},
                "autodeploy_ca_cert": "fixture-public-certificate",
                "images_download_timeout": 900, "images_rclone_retries": 3,
                "images_rclone_low_level_retries": 5,
                # Other stages use expressions unavailable to this consumer.
                "unrelated_job_value": "{{ absent_in_this_consumer }}",
            }
            source = work / "shared-inventory.yml"
            source.write_text(yaml.safe_dump({"all": {} if missing else {"vars": shared}}))
            inventory = "localhost,"
            loaders = []
            if filename == "aap-infra.yml":
                access = {key: shared.pop(key) for key in ("host_automation_user", "host_authorized_keys")}
                (work / "credentials").mkdir()
                (work / "credentials/access.yml").write_text(yaml.safe_dump(access))
                loaders.append(next(task for task in play["tasks"]
                                    if task["name"] == "Load the protected AutoDeploy accounts and authorized keys"))
                inventory_path = work / "hosts.yml"
                inventory_path.write_text(yaml.safe_dump({"all": {
                    "vars": {"dns_zone": "wrong-owner.invalid"},
                    "children": {
                        "hypervisors": {"hosts": {"selected-owner": {} if missing else shared}},
                        "aap_vms": {"hosts": {"aap27-v91": {
                            "vm_hypervisor": "another-owner" if wrong_owner else "selected-owner"}}},
                    }}}))
                inventory = str(inventory_path)
            fixture = {
                "name": "Verify only the existing shared inventory reader",
                "hosts": "localhost", "connection": "local", "gather_facts": False,
                "vars": {"autodeploy_secrets_dir": str(work),
                         "vaulted_aiops_automation_user": "demo-agent",
                         "aiops_infra_autodeploy_inventory": {"file": source.name},
                         "legacy_ssh_key": {"path": "/tmp/fixture-unused-ssh-key"},
                         "aiops_owner_name": "selected-owner", "usecase_target_aap": "aap27-v91"},
                "tasks": [*loaders, copy.deepcopy(load), copy.deepcopy(select),
                          {"name": "Require the unchanged consumer values",
                           "ansible.builtin.assert": {"that": expected}}],
            }
            path = work / "reader.yml"
            path.write_text(yaml.safe_dump([fixture], sort_keys=False))
            result = subprocess.run(
                ["ansible-playbook", "-i", inventory, str(path)],
                env={**os.environ, "ANSIBLE_LOCAL_TEMP": str(work / "ansible-tmp"),
                     "ANSIBLE_NOCOLOR": "1"},
                capture_output=True, text=True, timeout=30, check=False)
            return result.returncode, result.stdout + result.stderr

    def test_infrastructure_reader_preserves_shared_values_and_lazy_templates(self):
        code, output = self.run_reader("aap-infra.yml", [
            "aiops_net == {'address': '192.0.2.10', 'domain': 'demo.invalid'}",
            "aiops_dns_zone == 'example.invalid'", "aiops_dns_ttl == 600",
            "aiops_public_ipv4 == '198.51.100.10'", "aiops_https_port == 443",
            "aiops_ssh_port == 2222", "aiops_user == 'demo-agent'",
            "aiops_user_keys == ['fixture-public-key']",
            "aiops_ca_cert == 'fixture-public-certificate'",
        ])
        self.assertEqual(code, 0, output)

    def test_wrong_owner_fails_before_selecting_shared_values(self):
        code, output = self.run_reader("aap-infra.yml", ["false"], wrong_owner=True)
        self.assertNotEqual(code, 0, output)
        self.assertNotIn("Pick the shared values of the AutoDeploy inventory", output)

    def test_legacy_reader_preserves_hypervisor_and_download_values(self):
        code, output = self.run_reader("zabbix-legacy.yml", [
            "hostvars['hypervisor'].ansible_host == '192.0.2.10'",
            "hostvars['hypervisor'].ansible_port == 2222",
            "hostvars['hypervisor'].ansible_user == 'demo-agent'",
            "hostvars['hypervisor'].images_download_timeout == 900",
            "hostvars['hypervisor'].images_rclone_retries == 3",
            "hostvars['hypervisor'].images_rclone_low_level_retries == 5",
        ])
        self.assertEqual(code, 0, output)

    def test_missing_shared_variables_fail_instead_of_using_another_source(self):
        for filename in ("aap-infra.yml", "zabbix-legacy.yml"):
            with self.subTest(playbook=filename):
                code, output = self.run_reader(filename, ["false"], missing=True)
                self.assertNotEqual(code, 0, output)
                self.assertNotIn("Require the unchanged consumer values", output)


if __name__ == "__main__":
    unittest.main()
