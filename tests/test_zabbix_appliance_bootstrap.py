"""Offline appliance-bootstrap regressions for the project's core 2.20 EE.

Render the actual commands and check their shell syntax and selected outcomes.
Only printf and shell-function test doubles execute; no appliance, account,
password store or API is contacted. Live SSH/sudo verification remains separate.
"""

from pathlib import Path
import shlex
import subprocess
import unittest

import yaml
from ansible.parsing.dataloader import DataLoader
from ansible.template import Templar, trust_as_template


PLAYBOOK = (
    Path(__file__).resolve().parents[1]
    / "playbooks/deploy-zabbix-appliance.yml"
)
# Development default: output stays visible until production sets the switch.
NO_LOG_SWITCH = "{{ autodeploy_no_log | default(false) }}"


def tasks_in(tasks):
    for task in tasks:
        yield task
        for section in ("block", "rescue", "always"):
            yield from tasks_in(task.get(section, []))


class ApplianceBootstrapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plays = yaml.safe_load(PLAYBOOK.read_text())
        cls.guest_play = next(
            play for play in cls.plays if play.get("hosts") == "zabbix_appliance_ssh"
        )
        cls.tasks = list(tasks_in(cls.guest_play["tasks"]))
        cls.access_configuration = next(
            task for task in cls.tasks
            if "ansible_password" in task.get("vars", {})
        )
        cls.login_selection = next(
            task["ansible.builtin.set_fact"]["zabbix_bootstrap_required"]
            for task in cls.tasks
            if "zabbix_bootstrap_required" in task.get("ansible.builtin.set_fact", {})
        )
        cls.rotation = next(
            task for task in cls.tasks
            if "vaulted_aiops_zabbix_root_password_hash"
            in task.get("ansible.builtin.raw", "")
        )
        cls.fixture = {
            "aiops_user": "demo-automation",
            "aiops_user_keys": [
                "ssh-ed25519 AAAATESTONE first'quote",
                "ssh-ed25519 AAAATESTTWO demo; printf UNEXPECTED",
            ],
            "vaulted_aiops_zabbix_root_password_hash": "$6$testsalt$examplehash",
            "vaulted_aiops_zabbix_bootstrap_password": "synthetic-bootstrap-value",
        }

    def render(self, expression, variables=None):
        templar = Templar(
            loader=DataLoader(),
            variables={"infra": self.fixture, **(variables or {})},
        )
        return templar.template(trust_as_template(expression))

    def test_guest_uses_a_separate_ssh_alias_and_native_host_key_policy(self):
        host = next(
            task["ansible.builtin.add_host"]
            for play in self.plays
            for task in play.get("tasks", [])
            if "ansible.builtin.add_host" in task
        )
        self.assertNotEqual(host["name"], "zabbix")
        self.assertEqual(host["groups"], self.guest_play["hosts"])
        self.assertEqual(host["ansible_connection"], "ansible.builtin.ssh")
        self.assertNotIn("ansible_ssh_common_args", host)
        self.assertNotIn("ansible_ssh_extra_args", host)

    def test_ssh_banner_is_awaited_before_the_first_guest_login(self):
        # A fresh appliance serves HTTP before sshd (Job 9, aap27-v56).
        waits = [
            task["ansible.builtin.wait_for"]
            for play in self.plays[: self.plays.index(self.guest_play)]
            if play.get("hosts") == "localhost"
            for task in play.get("tasks", [])
            if "ansible.builtin.wait_for" in task
        ]
        self.assertEqual(len(waits), 1)
        self.assertEqual(waits[0]["port"], 22)
        self.assertEqual(waits[0]["search_regex"], "OpenSSH")

    def test_guest_setup_requires_no_target_python(self):
        self.assertFalse(self.guest_play["gather_facts"])
        actions = {
            key for task in self.tasks for key in task if key.startswith("ansible.")
        }
        self.assertEqual(
            actions,
            {
                "ansible.builtin.raw", "ansible.builtin.assert",
                "ansible.builtin.meta", "ansible.builtin.set_fact",
            },
        )

    def test_all_rendered_commands_have_valid_shell_syntax(self):
        commands = [
            task["ansible.builtin.raw"] for task in self.tasks
            if "ansible.builtin.raw" in task
        ]
        for command in commands:
            with self.subTest(command=command.splitlines()[0]):
                result = subprocess.run(
                    ["sh", "-n"], input=self.render(command), text=True,
                    capture_output=True, check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_multiple_public_keys_remain_separate_and_shell_quoted(self):
        command = next(
            task["ansible.builtin.raw"] for task in self.tasks
            if "authorized_keys" in task.get("ansible.builtin.raw", "")
        )
        line = next(
            line for line in self.render(command).splitlines()
            if line.startswith("printf '%s\\n' ")
        )
        # Execute only the rendered printf, removing its temporary-file redirect.
        result = subprocess.run(
            ["sh", "-c", line.rsplit(" > ", 1)[0]], text=True,
            capture_output=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "\n".join(self.fixture["aiops_user_keys"]) + "\n")

    def test_bootstrap_password_scope_ends_before_root_rotation(self):
        configuration = self.access_configuration
        self.assertEqual(configuration["no_log"], NO_LOG_SWITCH)
        for bootstrap in (False, True):
            with self.subTest(bootstrap=bootstrap):
                variables = {"zabbix_bootstrap_required": bootstrap}
                self.assertEqual(
                    self.render(configuration["become"], variables), not bootstrap
                )
                self.assertEqual(
                    self.render(configuration["vars"]["ansible_user"], variables),
                    "root" if bootstrap else self.fixture["aiops_user"],
                )
                self.assertEqual(
                    self.render(configuration["vars"]["ansible_password"], variables),
                    self.fixture["vaulted_aiops_zabbix_bootstrap_password"]
                    if bootstrap else None,
                )
        self.assertEqual(self.rotation["no_log"], NO_LOG_SWITCH)
        self.assertTrue(self.guest_play["become"])
        self.assertNotIn("ansible_password", self.guest_play.get("vars", {}))
        self.assertNotIn("ansible_password", self.rotation.get("vars", {}))
        self.assertFalse(any(
            task is self.rotation for task in tasks_in(configuration["block"])
        ))
        self.assertIs(self.guest_play["tasks"][-1], self.rotation)

    def test_existing_login_still_converges_account_keys_and_sudo_once(self):
        self.assertFalse(self.render(
            self.login_selection,
            {"zabbix_automation_probe": {"rc": 0, "stdout": "0\n"}},
        ))
        self.assertIn(self.access_configuration, self.guest_play["tasks"])
        self.assertNotIn("when", self.access_configuration)
        self.assertNotIn("rescue", self.access_configuration)
        commands = [
            task["ansible.builtin.raw"]
            for task in self.access_configuration["block"]
        ]
        for command in commands:
            self.assertEqual(
                sum(task.get("ansible.builtin.raw") == command for task in self.tasks), 1
            )
        self.assertEqual(len(commands), 3)
        self.assertTrue(any("useradd" in command for command in commands))
        self.assertTrue(any("authorized_keys" in command for command in commands))
        self.assertTrue(any("visudo" in command for command in commands))

    def test_shared_login_rejects_unreachable_failed_or_non_root_results(self):
        probe = next(
            task for task in self.tasks
            if task.get("register") == "zabbix_automation_verified"
        )
        assertion = next(
            task for task in self.guest_play["tasks"]
            if "ansible.builtin.assert" in task
        )
        self.assertTrue(probe["ignore_unreachable"])
        cases = (
            ({"rc": 0, "stdout": "0\r\n"}, True),
            ({"unreachable": True}, False),
            ({"rc": 1, "stdout": ""}, False),
            ({"rc": 0, "stdout": "1000\n"}, False),
        )
        for result, expected in cases:
            with self.subTest(result=result):
                conditions = [
                    self.render("{{ (" + expression + ") }}", {probe["register"]: result})
                    for expression in assertion["ansible.builtin.assert"]["that"]
                ]
                self.assertEqual(all(conditions), expected)
                self.assertEqual(
                    self.render(
                        self.login_selection, {"zabbix_automation_probe": result}
                    ),
                    not expected,
                )

    def test_root_hash_changes_only_when_different(self):
        expected = self.fixture["vaulted_aiops_zabbix_root_password_hash"]
        command = self.render(self.rotation["ansible.builtin.raw"])
        for current, changes in ((expected, False), ("previous-test-hash", True)):
            with self.subTest(changes=changes):
                # Test doubles prevent access to the real shadow/password store.
                prefix = (
                    "getent() { printf '%s\\n' "
                    + shlex.quote("root:" + current + ":0:0:99999:7:::")
                    + "; }\nchpasswd() { IFS= read -r record; "
                    + "[ \"$1\" = --encrypted ] && [ \"$record\" = "
                    + shlex.quote("root:" + expected)
                    + " ] || return 91; printf 'PASSWORD_STORE_UPDATED\\n'; }\n"
                )
                result = subprocess.run(
                    ["sh", "-c", prefix + command], text=True,
                    capture_output=True, check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(
                    "PASSWORD_STORE_UPDATED" in result.stdout, changes
                )
                self.assertEqual(
                    "AIOPS_ROOT_PASSWORD_CHANGED" in result.stdout, changes
                )


if __name__ == "__main__":
    unittest.main()
