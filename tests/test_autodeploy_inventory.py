"""Exercise the infrastructure input checks with native Ansible and generic data.

Python selects the actual first-play tasks of playbooks/aap-infra.yml and runs
them against a synthetic AutoDeploy-style inventory, without downloads or
remote hosts. Reason/dependencies: README.md#tests.
"""

import copy
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import yaml


ROOT = Path(__file__).resolve().parents[1]
TASKS = [
    "Require the selected AAP, a supported tag path and the managed inputs",
    "Select the owner hypervisor and the local Gateway login",
    "Pick the shared values of the owner hypervisor",
]
SHARED = {
    "net_internal": {"address": "192.0.2.10", "domain": "demo.invalid"},
    "dns_zone": "example.invalid",
    "host_web_edge_https_port": 443, "host_ssh_internal_port": 2222,
    "host_automation_user": "demo-agent",
    "host_authorized_keys": {"demo-agent": ["fixture-public-key"]},
    "autodeploy_ca_cert": "fixture-public-certificate",
    # Other stages use expressions unavailable to this consumer.
    "unrelated_job_value": "{{ absent_in_this_consumer }}",
}


class InfrastructureInputTests(unittest.TestCase):
    def run_inputs(self, expected, owner="selected-owner", missing=False, extra=None):
        play = yaml.safe_load((ROOT / "playbooks/aap-infra.yml").read_text())[0]
        tasks = [copy.deepcopy(next(task for task in play["tasks"] if task.get("name") == name))
                 for name in TASKS]
        with tempfile.TemporaryDirectory(prefix="aiops-inventory-test-") as temporary:
            work = Path(temporary)
            inventory = work / "hosts.yml"
            inventory.write_text(yaml.safe_dump({"all": {
                "vars": {"dns_zone": "wrong-owner.invalid"},
                "children": {
                    "hypervisors": {"hosts": {
                        "selected-owner": {} if missing else SHARED, "other-owner": {}}},
                    "aap_vms": {"hosts": {"aap27-v91": {"vm_hypervisor": owner}}},
                }}}))
            values = {"cac_repository": "example/base-private", "cac_repository_ref": "main",
                      "aiops_cac_repository": "example/aiops-private", "aiops_cac_repository_ref": "main",
                      "usecase_target_aap": "aap27-v91", "deployment_version": "v91",
                      "counter_git_username": "fixture", "counter_git_token": "fixture",
                      **(extra or {})}
            fixture = {
                "name": "Verify only the infrastructure input checks",
                "hosts": "localhost", "connection": "local", "gather_facts": False,
                "vars": values,
                "tasks": tasks + [{"name": "Require the expected consumer values",
                                   "ansible.builtin.assert": {"that": expected}}],
            }
            path = work / "inputs.yml"
            path.write_text(yaml.safe_dump([fixture], sort_keys=False))
            result = subprocess.run(
                ["ansible-playbook", "-i", str(inventory), str(path)],
                env={**os.environ, "ANSIBLE_LOCAL_TEMP": str(work / "ansible-tmp"),
                     "ANSIBLE_NOCOLOR": "1"},
                capture_output=True, text=True, timeout=30, check=False)
            return result.returncode, result.stdout + result.stderr

    def test_owner_comes_from_the_aap_record_and_shared_values_from_the_owner(self):
        code, output = self.run_inputs([
            "aiops_owner_name == 'selected-owner'",
            "aiops_net == {'address': '192.0.2.10', 'domain': 'demo.invalid'}",
            "aiops_dns_zone == 'example.invalid'", "aiops_https_port | int == 443",
            "aiops_ssh_port | int == 2222", "aiops_user == 'demo-agent'",
            "aiops_user_keys == ['fixture-public-key']",
            "aiops_ca_cert == 'fixture-public-certificate'",
        ])
        self.assertEqual(code, 0, output)

    def test_unknown_owner_fails_before_selecting_shared_values(self):
        code, output = self.run_inputs(["false"], owner="unregistered-owner")
        self.assertNotEqual(code, 0, output)
        self.assertNotIn("Pick the shared values of the owner hypervisor", output)

    def test_mismatched_deployment_version_is_refused(self):
        code, output = self.run_inputs(["false"], extra={"deployment_version": "v92"})
        self.assertNotEqual(code, 0, output)
        self.assertNotIn("Select the owner hypervisor", output)

    def test_missing_shared_variables_fail_instead_of_using_another_source(self):
        code, output = self.run_inputs(["false"], missing=True)
        self.assertNotEqual(code, 0, output)
        self.assertNotIn("Require the expected consumer values", output)


if __name__ == "__main__":
    unittest.main()
