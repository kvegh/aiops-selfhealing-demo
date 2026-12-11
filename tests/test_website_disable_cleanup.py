"""Exercise the actual website cleanup task with native local Ansible.

The standard-library fixture owns only temporary files. Its purpose and limits
are documented in README.md beside website lifecycle; no runtime helper is added.
"""

import copy
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import yaml


ROOT = Path(__file__).resolve().parents[1]


class WebsiteDisableCleanupTests(unittest.TestCase):
    def run_cleanup(self, state, repeat=False):
        runner = shutil.which("ansible-playbook")
        self.assertIsNotNone(runner, "The existing target Ansible runtime is required")
        plays = yaml.safe_load((ROOT / "playbooks/demo_website.yml").read_text())
        names = [task["name"] for task in plays[0]["tasks"]]
        cleanup_index = names.index("Remove the disabled website's webhook target")
        self.assertLess(cleanup_index, names.index("Check the nginx configuration"))
        task = copy.deepcopy(plays[0]["tasks"][cleanup_index])
        task["register"] = "fixture_cleanup"
        with tempfile.TemporaryDirectory(prefix="website-disable-cleanup-") as temporary:
            directory = Path(temporary)
            selected = directory / "redhat.v37.example.invalid-panic.conf"
            adjacent = directory / "redhat.v370.example.invalid-panic.conf"
            unrelated = directory / "another.example.invalid-panic.conf"
            for path in (selected, adjacent, unrelated):
                path.write_text("fixture-owned-webhook")
            tasks = [task]
            if repeat:
                tasks.append(copy.deepcopy(task))
                tasks.append({"name": "Check repeated cleanup",
                              "ansible.builtin.assert": {
                                  "that": "not fixture_cleanup.changed"}})
            playbook = directory / "cleanup.yml"
            playbook.write_text(yaml.safe_dump([{
                "name": "Run actual website include cleanup",
                "hosts": "localhost", "connection": "local", "gather_facts": False,
                "vars": {"website_panic_include": str(selected),
                         "demo_website_state": state},
                "tasks": tasks,
            }]))
            result = subprocess.run([runner, "-i", "localhost,", str(playbook)],
                                    env=dict(os.environ, ANSIBLE_NOCOLOR="1",
                                             ANSIBLE_LOCAL_TEMP=str(directory / "local")),
                                    capture_output=True, text=True, timeout=30)
            return result, selected.exists(), adjacent.read_text(), unrelated.read_text()

    def test_disabled_removes_only_the_selected_include_and_repeats_cleanly(self):
        result, selected, adjacent, unrelated = self.run_cleanup("disabled", repeat=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse(selected)
        self.assertEqual(adjacent, "fixture-owned-webhook")
        self.assertEqual(unrelated, "fixture-owned-webhook")

    def test_enabled_keeps_its_include(self):
        result, selected, adjacent, unrelated = self.run_cleanup("enabled")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(selected)
        self.assertEqual(adjacent, "fixture-owned-webhook")
        self.assertEqual(unrelated, "fixture-owned-webhook")


if __name__ == "__main__":
    unittest.main()
