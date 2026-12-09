"""Render AIOps setup/runtime paths for the fresh CCNG 2.x managed layout.

Uses generic inputs and the existing core 2.20 execution environment only.
No Claude process, login, MCP endpoint or deployed host is contacted.
Supporting-code purpose: README.md#architecture.
"""

from pathlib import Path
import unittest

import yaml
from ansible.parsing.dataloader import DataLoader
from ansible.template import Templar, trust_as_template


ROOT = Path(__file__).resolve().parents[1]


def trusted(value):
    """Match Ansible's trust tagging when reading our source and fixture YAML."""
    if isinstance(value, str):
        return trust_as_template(value)
    if isinstance(value, dict):
        return {key: trusted(item) for key, item in value.items()}
    if isinstance(value, list):
        return [trusted(item) for item in value]
    return value


class ClaudeLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.setup = yaml.safe_load((ROOT / "playbooks/claude-mcp.yml").read_text())[0]
        cls.runtime = yaml.safe_load((ROOT / "playbooks/claude-analyse-fix.yml").read_text())[0]

    def render(self, value):
        variables = {
            "claude_agent_user": "demo-agent",
            "claude_workspace_root": "/home/demo-agent/ccng-wd",
            "claude_config_dir": "{{ claude_workspace_root }}/claude",
            "claude_workspace": "{{ claude_workspace_root }}/projects/demo",
            "claude_home": "/home/demo-agent",
            "claude_ssh_dir": "{{ claude_home }}/.config/linux-mcp/ssh",
            "claude_user": {"uid": 1234},
            "ansible_facts": {"getent_passwd": {"demo-agent": ["x", "1234"]}},
            "claude_env": self.setup["vars"]["claude_env"],
        }
        templar = Templar(loader=DataLoader(), variables=trusted(variables))
        return templar.template(trusted(value))

    def setup_task(self, name):
        return next(task for task in self.setup["tasks"] if task["name"] == name)

    def test_settings_and_both_native_launches_share_one_profile(self):
        settings = self.setup_task("Install the user settings (provider, model, permissions)")
        preflight = self.setup_task("Check the MCP servers")
        runtime = next(task for task in self.runtime["tasks"] if task["name"] == "Run Claude")
        settings_path = Path(self.render(settings["ansible.builtin.template"]["dest"]))
        preflight_env = self.render(preflight["environment"])
        runtime_env = self.render(runtime["environment"])
        self.assertEqual(settings_path, Path(preflight_env["CLAUDE_CONFIG_DIR"]) / "settings.json")
        self.assertEqual(runtime_env["CLAUDE_CONFIG_DIR"], preflight_env["CLAUDE_CONFIG_DIR"])
        self.assertEqual(runtime_env["CLAUDE_CONFIG_DIR"], "/home/demo-agent/ccng-wd/claude")
        self.assertEqual(preflight_env["XDG_RUNTIME_DIR"], "/run/user/1234")
        self.assertEqual(runtime_env["XDG_RUNTIME_DIR"], "/run/user/1234")
        self.assertEqual(settings["ansible.builtin.template"]["mode"], "0600")

    def test_managed_parents_profile_and_project_are_created_owner_private(self):
        directories = self.setup_task("Create the workspace and configuration directories")
        paths = self.render(directories["loop"])
        expected = [
            "/home/demo-agent/ccng-wd",
            "/home/demo-agent/ccng-wd/projects",
            "/home/demo-agent/ccng-wd/projects/demo",
            "/home/demo-agent/ccng-wd/claude",
        ]
        self.assertEqual(paths[:4], expected)
        self.assertEqual(directories["ansible.builtin.file"]["mode"], "0700")
        self.assertEqual(self.render(directories["ansible.builtin.file"]["owner"]), "demo-agent")

    def test_mcp_definitions_guardrails_and_native_runs_share_project(self):
        project = Path("/home/demo-agent/ccng-wd/projects/demo")
        for task_name, module, filename in (
            ("Install the guardrails", "ansible.builtin.copy", "CLAUDE.md"),
            ("Write the MCP server definitions", "ansible.builtin.template", ".mcp.json"),
        ):
            with self.subTest(task=task_name):
                task = self.setup_task(task_name)
                self.assertEqual(Path(self.render(task[module]["dest"])), project / filename)
        preflight = self.setup_task("Check the MCP servers")
        runtime = next(task for task in self.runtime["tasks"] if task["name"] == "Run Claude")
        self.assertEqual(Path(self.render(preflight["args"]["chdir"])), project)
        self.assertEqual(Path(self.render(runtime["ansible.builtin.command"]["chdir"])), project)
        self.assertEqual(runtime["become_user"], preflight["become_user"])
        self.assertTrue(self.setup_task("Write the MCP server definitions")["no_log"])
        self.assertTrue(self.setup_task("Install the Google credentials for Vertex AI")["no_log"])


if __name__ == "__main__":
    unittest.main()
