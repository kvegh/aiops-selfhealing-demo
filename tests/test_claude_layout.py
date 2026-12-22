"""Render AIOps setup/runtime paths for the fresh CCNG 2.x managed layout.

Uses generic inputs and the existing core 2.20 execution environment only.
No Claude process, login, MCP endpoint or deployed host is contacted.
Supporting-code purpose: README.md#architecture.
"""

import base64
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import yaml
from ansible.parsing.dataloader import DataLoader
from ansible.template import Templar, trust_as_template


ROOT = Path(__file__).resolve().parents[1]
# Development default: output stays visible until production sets the switch.
NO_LOG_SWITCH = "{{ autodeploy_no_log | default(false) }}"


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

        cls.guardrails = yaml.safe_load((ROOT / "playbooks/tasks/claude-guardrails.yml").read_text())

    def render(self, value, **extra):
        variables = {
            "claude_agent_user": "demo-agent",
            "claude_workspace_root": "/home/demo-agent/ccng-wd",
            "claude_config_dir": "{{ claude_workspace_root }}/claude",
            "claude_workspace": "{{ claude_workspace_root }}/projects/demo",
            "claude_home": "/home/demo-agent",
            "claude_ssh_dir": "{{ claude_home }}/.config/linux-mcp/ssh",
            "ansible_facts": {"getent_passwd": {"demo-agent": ["x", "1234"]}},
            "claude_env": self.setup["vars"]["claude_env"],
        }
        variables.update(extra)
        templar = Templar(loader=DataLoader(), variables=trusted(variables))
        return templar.template(trusted(value))

    def setup_task(self, name):
        return next(task for task in self.setup["tasks"] + self.guardrails if task["name"] == name)

    def test_settings_and_both_native_launches_share_one_profile(self):
        settings = self.setup_task("Install the AIOps permission profile in the user settings")
        preflight = self.setup_task("Check the selected MCP server")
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
        self.assertEqual(self.render(directories["become_user"]), "demo-agent")

    def test_mcp_definitions_guardrails_and_native_runs_share_project(self):
        project = Path("/home/demo-agent/ccng-wd/projects/demo")
        for task_name, module, filename in (
            ("Install the guardrails", "ansible.builtin.copy", "CLAUDE.md"),
            ("Write the MCP server definitions", "ansible.builtin.template", ".mcp.json"),
        ):
            with self.subTest(task=task_name):
                task = self.setup_task(task_name)
                self.assertEqual(Path(self.render(task[module]["dest"])), project / filename)
        preflight = self.setup_task("Check the selected MCP server")
        runtime = next(task for task in self.runtime["tasks"] if task["name"] == "Run Claude")
        self.assertEqual(Path(self.render(preflight["ansible.builtin.command"]["chdir"])), project)
        self.assertEqual(Path(self.render(runtime["ansible.builtin.command"]["chdir"])), project)
        self.assertEqual(runtime["become_user"], preflight["become_user"])
        self.assertEqual(self.setup_task("Write the MCP server definitions")["no_log"], NO_LOG_SWITCH)

    def test_ccng_sessions_see_the_guardrails_and_user_level_servers(self):
        projects = Path("/home/demo-agent/ccng-wd/projects")
        task = self.setup_task("Make the guardrails visible to CCNG sessions")["ansible.builtin.file"]
        self.assertEqual(Path(self.render(task["dest"])), projects / "CLAUDE.md")
        self.assertEqual(self.render(task["src"]), "demo/CLAUDE.md")
        self.assertEqual(task["state"], "link")
        register = self.setup_task("Register the selected MCP server at Claude user level")
        self.assertIn("--scope user", register["ansible.builtin.shell"]["cmd"])
        self.assertEqual(register["no_log"], NO_LOG_SWITCH)

    def test_codex_receives_the_same_server_in_codex_home(self):
        task = self.setup_task("Register the selected MCP server for Codex")
        module = task["ansible.builtin.blockinfile"]
        self.assertEqual(self.render(module["path"]), "/home/demo-agent/ccng-wd/codex/config.toml")
        self.assertEqual(module["mode"], "0600")
        self.assertEqual(task["no_log"], NO_LOG_SWITCH)
        server = {"type": "stdio", "command": "podman", "args": ["run", "--rm", "-i"]}
        block = self.render(module["block"], claude_mcp_service="zabbix", codex_server=server)
        self.assertEqual(block.splitlines()[:3], ["[mcp_servers.zabbix]", 'command = "podman"',
                                                  'args = ["run", "--rm", "-i"]'])

    def render_service(self, name, existing, profile):
        inputs = {
            "claude_mcp_service": name,
            "claude_existing": existing,
            "claude_servers": existing.get("mcpServers", {}),
            "claude_settings": profile,
            "claude_aap_mcp_server": "aap-mcp",
        }
        if name == "linux-mcp":
            inputs.update(linux_mcp_remote_user="sample", linux_mcp_image="registry.invalid/image@sha256:" + "a" * 64)
        elif name == "zabbix":
            inputs.update(zabbix_mcp_source={"version": "b" * 40})
        output = []
        for template in ("claude-mcp.json.j2", "claude-user-settings.json.j2"):
            text = (ROOT / "playbooks/templates" / template).read_text()
            rendered = self.render(text, **inputs)
            output.append(json.loads(rendered) if isinstance(rendered, str) else rendered)
        return output

    def test_independent_mcp_updates_keep_the_provider_and_are_repeatable(self):
        # The TRA use case writes the provider settings; AIOps must keep them.
        provider = {"env": {"CLAUDE_CODE_USE_VERTEX": "1"}, "model": "sample"}
        for first, second in (("linux-mcp", "zabbix"), ("zabbix", "linux-mcp")):
            with self.subTest(first=first):
                config, profile = {"mcpServers": {"other": {"url": "untouched"}}}, dict(provider)
                for name in (first, second):
                    previous = copy.deepcopy(config["mcpServers"])
                    config, profile = self.render_service(name, config, profile)
                    for key in previous:
                        self.assertEqual(config["mcpServers"][key], previous[key])
                    self.assertEqual([config, profile], self.render_service(name, config, profile))
                self.assertEqual(set(config["mcpServers"]), {"other", first, second})
                self.assertEqual(profile["env"], provider["env"])
                self.assertEqual(profile["model"], provider["model"])
                self.assertEqual(set(profile["enabledMcpjsonServers"]), {first, second})
                self.assertFalse(profile["enableAllProjectMcpServers"])
                allow = profile["permissions"]["allow"]
                self.assertIn("mcp__linux-mcp", allow)
                self.assertIn("mcp__zabbix", allow)
                self.assertIn("mcp__aap-mcp__job_templates_launch_create", allow)
                self.assertEqual(profile["permissions"]["defaultMode"], "dontAsk")
                self.assertEqual(profile["permissions"]["deny"],
                                 ["Bash", "Edit", "Write", "NotebookEdit", "WebFetch", "WebSearch"])

    def test_native_handshake_rejects_process_and_connection_failures(self):
        task = self.setup_task("Check the selected MCP server")
        self.assertEqual(task["no_log"], NO_LOG_SWITCH)
        self.assertEqual(self.render(task["ansible.builtin.command"]["argv"], claude_mcp_service="linux-mcp"),
                         ["/usr/local/bin/claude", "mcp", "get", "linux-mcp"])
        for rc, line, failure in ((0, "  Status: ✓ Connected", False), (1, "Status: ✓ Connected", True),
                                  (0, "Status: ✗ Failed to connect", True), (0, "other: ✓ Connected", True)):
            result = {"rc": rc, "stdout_lines": [line]}
            self.assertEqual(self.render("{{ " + task["failed_when"] + " }}", claude_mcp_result=result), failure)

    def test_template_identity_and_host_mismatches_stop_before_configuration(self):
        checks = self.setup["tasks"][:1]
        variables = dict(claude_mcp_service="zabbix", claude_templates=self.setup["vars"]["claude_templates"],
                         awx_job_template_name="AIOps - Configure Zabbix MCP", ansible_check_mode=False,
                         ansible_play_hosts_all=["tra"], groups={"claude_tra": ["tra"]},
                         usecase_target_aap="aap27-v01", aiops_tra_vm_name="tra-aiops-v01",
                         ansible_facts={"hostname": "tra-aiops-v01"}, ansible_host="tra-aiops-v01.example.invalid",
                         claude_workspace="{{ claude_workspace_root }}/projects/aiops-selfhealing")
        def permitted(**changes):
            return all(self.render("{{ " + condition + " }}", **(variables | changes))
                       for task in checks for condition in task["ansible.builtin.assert"]["that"])
        self.assertTrue(permitted())
        self.assertFalse(permitted(claude_mcp_service="aap-mcp"))
        self.assertFalse(permitted(claude_mcp_service="linux-mcp"))
        self.assertFalse(permitted(ansible_facts={"hostname": "other"}))
        self.assertFalse(permitted(aiops_tra_vm_name="tra-aiops-v02"))

    def test_zabbix_uses_only_httpapi_on_the_appliance(self):
        tasks = yaml.safe_load((ROOT / "playbooks/tasks/claude-zabbix-mcp.yml").read_text())
        delegated = [task for task in tasks if "delegate_to" in task]
        self.assertEqual(len(delegated), 1)
        token = delegated[0]
        self.assertEqual(token["vars"]["ansible_connection"], "ansible.netcommon.httpapi")
        self.assertEqual(token["when"], "not claude_zabbix_file.stat.exists")
        self.assertEqual(token["no_log"], NO_LOG_SWITCH)
        self.assertFalse(token["become"])

    def test_unapproved_project_entry_cannot_grant_itself_access(self):
        existing = {"mcpServers": {"linux-mcp": {"command": "unapproved"}}}
        config, profile = self.render_service("zabbix", existing, {})
        self.assertIn("linux-mcp", config["mcpServers"])
        self.assertNotIn("linux-mcp", profile["enabledMcpjsonServers"])
        self.assertNotIn("mcp__linux-mcp", profile["permissions"]["allow"])

    def test_zabbix_token_reuse_requires_one_saved_token_and_the_same_endpoint(self):
        tasks = yaml.safe_load((ROOT / "playbooks/tasks/claude-zabbix-mcp.yml").read_text())
        checks = tasks[-1]["block"][0]["ansible.builtin.assert"]["that"]
        token = "b" * 64
        endpoint = "http://zabbix.example.invalid"
        config = (ROOT / "playbooks/templates/zabbix-mcp.toml.j2").read_text()
        content = self.render(config, claude_zabbix_url=endpoint, claude_zabbix_api_token=token)
        for data, valid in ((content, True), (content * 2, False), (content.replace("zabbix.", "other."), False)):
            inputs = dict(tasks[-1]["vars"], claude_zabbix_url=endpoint, claude_zabbix_file={"stat": {"exists": True}},
                          claude_zabbix_config={"content": base64.b64encode(data.encode()).decode()})
            passed = all(self.render("{{ " + condition + " }}", **inputs) for condition in checks)
            self.assertEqual(passed, valid)
            if passed:
                self.assertEqual(self.render("{{ claude_zabbix_api_token }}", **inputs), token)

    def test_native_final_guard_requires_process_success_and_verified_recovery(self):
        # Execute the real register/parser/final guard with a harmless local
        # process. No Claude binary, model, credential or API is contacted.
        # Justification: ../README.md#claude-process-result-check.
        native_run = next(task for task in self.runtime["tasks"] if task["name"] == "Run Claude")
        parser = next(task for task in self.runtime["tasks"] if task["name"] == "Read Claude's result")
        guard = next(task for task in self.runtime["tasks"] if task["name"] == "Require a successful run and the recovery")
        with tempfile.TemporaryDirectory(prefix="aiops-claude-result-") as temporary:
            work = Path(temporary)
            cases = [(0, False, '0', True), (1, False, '0', False),
                     (124, False, '0', False), (0, True, '0', False), (0, False, '1', False)]
            for code, is_error, recovery, expected in cases:
                with self.subTest(code=code, is_error=is_error, recovery=recovery):
                    run = copy.deepcopy(native_run)
                    run['ansible.builtin.command'] = {'argv': [sys.executable, '-c',
                        'import json,sys; print(json.dumps(' + repr({'is_error': is_error}) + ')); sys.exit(' + str(code) + ')']}
                    for key in ['become', 'become_user', 'environment']:
                        run.pop(key, None)
                    fixture = [{'name': 'Check native process result admission', 'hosts': 'localhost',
                                'connection': 'local', 'gather_facts': False,
                                'vars': {'claude_trigger': {'json': {'result': [{'value': recovery}]}}},
                                'tasks': [run, copy.deepcopy(parser), copy.deepcopy(guard)]}]
                    path = work / 'fixture.yml'
                    path.write_text(yaml.safe_dump(fixture, sort_keys=False))
                    result = subprocess.run(['ansible-playbook', '-i', 'localhost,', str(path)],
                        env={**os.environ, 'ANSIBLE_LOCAL_TEMP': str(work / 'ansible-tmp'), 'ANSIBLE_NOCOLOR': '1'},
                        capture_output=True, text=True, timeout=30, check=False)
                    self.assertEqual(result.returncode == 0, expected, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
