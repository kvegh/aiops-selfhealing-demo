"""Execute the TRA control playbook with native Ansible and synthetic jobs.

The small controller action substitutes record child launches instead of calling
AAP. They test parent target/order/failure behavior, not controller API/RBAC.
Reason/dependencies: README.md#tra-control-source-tests. No managed host,
credential source, network service or provider is contacted.
"""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import yaml
from ansible.parsing.dataloader import DataLoader
from ansible.template import Templar, trust_as_template


ROOT = Path(__file__).resolve().parents[1]
JOBS = [
    "Deploy External Prerequirements: aiops_selfhealing",
    "AIOps - Deploy Claude and MCP",
    "AIOps - Configure Linux MCP",
    "AIOps - Configure Zabbix MCP",
    "Deploy Command Center NG",
]

# This test-only substitute lets the native executor exercise the actual play.
# It never opens a connection. See README.md#tra-control-source-tests.
ACTION = r"""
import json
from pathlib import Path
from ansible.plugins.action import ActionBase

class ActionModule(ActionBase):
    _VALID_ARGS = frozenset({
        "job_template", "organization", "extra_vars", "inventory", "limit",
        "credentials", "tags", "job_id", "timeout", "controller_host",
        "controller_oauthtoken", "validate_certs"
    })
    def run(self, tmp=None, task_vars=None):
        result = super().run(tmp, task_vars)
        path = Path(task_vars["fixture_log"])
        events = json.loads(path.read_text()) if path.exists() else []
        args = self._task.args
        launching = self._task.action.endswith("job_launch")
        if launching:
            name = args["job_template"]
            job_id = 100 + sum(event["event"] == "launch" for event in events)
            values = {key: value for key, value in args.items()
                      if key not in {"controller_host", "controller_oauthtoken"}}
            event = {"event": "launch", "template": name, "id": job_id,
                     "arguments": values}
            result.update(id=job_id, status="pending", changed=True)
        else:
            launch = next(event for event in events
                          if event["event"] == "launch" and event["id"] == args["job_id"])
            name = launch["template"]
            event = {"event": "wait", "template": name, "id": args["job_id"],
                     "validate_certs": args["validate_certs"]}
            result.update(status="successful", changed=False)
        events.append(event)
        path.write_text(json.dumps(events))
        if task_vars.get("fixture_failure") == name:
            if task_vars.get("fixture_failure_mode", "wait") == ("launch" if launching else "wait"):
                result.update(status=task_vars.get("fixture_status", "failed"))
                if launching:
                    result.update(failed=True, msg="Synthetic launch refusal")
        return result
"""


class TraDeploymentTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="aiops-tra-test-")
        self.addCleanup(temporary.cleanup)
        self.work = Path(temporary.name)
        collection = self.work / "collections/ansible_collections/ansible/controller"
        for folder in ("plugins/action", "plugins/modules", "plugins/lookup", "meta"):
            (collection / folder).mkdir(parents=True)
        for name in ("job_launch", "job_wait"):
            (collection / "plugins/action" / (name + ".py")).write_text(ACTION)
            (collection / "plugins/modules" / (name + ".py")).write_text(
                "# Test-only module marker; execution uses the action substitute.\n")
        (collection / "plugins/lookup/controller_api.py").write_text("""
import json
from pathlib import Path
from ansible.plugins.lookup import LookupBase
class LookupModule(LookupBase):
    def run(self, terms, variables=None, **kwargs):
        if terms[0] == 'job_templates':
            if kwargs['query_params']['name'] == 'Deploy Command Center NG':
                user = variables.get('fixture_ccng_user', 'fixture-agent')
                if Path(variables['fixture_log']).exists():
                    user = variables.get('fixture_changed_user', user)
                settings = {'protected': 'synthetic-private-value'}
                if user is not None:
                    settings['command_center_user'] = user
                return [dict(id=11, extra_vars=json.dumps(settings), ask_inventory_on_launch=True,
                             ask_credential_on_launch=True, ask_variables_on_launch=variables.get('fixture_prompt', False))]
            return [dict(id=10, extra_vars={'usecase_target_aap': variables.get('fixture_target', variables['usecase_target_aap'])},
                         ask_tags_on_launch=True, survey_enabled=True, job_tags='', skip_tags='')]
        return [dict(spec=[dict(variable='deployment_version')])]
""")
        (collection / "galaxy.yml").write_text(
            "namespace: ansible\nname: controller\nversion: 0.0.0\n")
        self.inventory = self.work / "inventory"
        self.inventory.write_text("localhost ansible_connection=local\n[claude_tra]\ntra claude_agent_user=fixture-agent aiops_tra_service_user=fixture-agent aiops_automation_user=fixture-automation\n")
        self.log = self.work / "events.json"
        self.values = {
            "fixture_log": str(self.log),
            "aiops_tra_vm_name": "tra-aiops-v91",
            "usecase_target_aap": "aap99-v91",
            "tra_linux_mcp": True,
            "tra_zabbix_mcp": True,
        }
        self.env = {
            **os.environ,
            "ANSIBLE_COLLECTIONS_PATH": str(self.work / "collections"),
            "ANSIBLE_LOCAL_TEMP": str(self.work / "ansible-tmp"),
            "ANSIBLE_NOCOLOR": "1",
            "AAP_HOSTNAME": "",
            "AAP_TOKEN": "",
            "CONTROLLER_HOST": "https://aap99.v91.example.invalid",
            "CONTROLLER_OAUTH_TOKEN": "synthetic-fixture-token",
        }

    def run_play(self, values=None, env=None, play=None, tags=None):
        self.log.unlink(missing_ok=True)
        variables = self.work / "vars.json"
        variables.write_text(json.dumps({**self.values, **(values or {})}))
        path = ROOT / "playbooks/deploy-tra.yml"
        if play is not None:
            path = self.work / "play.yml"
            path.write_text(yaml.safe_dump(play, sort_keys=False))
        command = ["ansible-playbook", "-i", str(self.inventory), str(path),
                   "-e", "@" + str(variables)]
        if tags:
            command.extend(["--tags", tags])
        result = subprocess.run(
            command,
            env={**self.env, **(env or {})}, capture_output=True, text=True,
            timeout=30, check=False)
        events = json.loads(self.log.read_text()) if self.log.exists() else []
        return result, events

    def test_exact_target_order_and_one_ccng_job(self):
        result, events = self.run_play()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual([(event["event"], event["template"]) for event in events],
                         [(action, name) for name in JOBS for action in ("launch", "wait")])
        launches = [event for event in events if event["event"] == "launch"]
        self.assertEqual(launches[0]["arguments"]["extra_vars"], {"deployment_version": "v91"})
        self.assertEqual(launches[0]["arguments"]["tags"], "aiops_tra_prepare")
        for launch in launches[1:-1]:
            self.assertNotIn("extra_vars", launch["arguments"])
            self.assertNotIn("credentials", launch["arguments"])
        installer = launches[-1]["arguments"]
        self.assertEqual(installer["inventory"], "AIOps Inventory")
        self.assertEqual(installer["limit"], "tra")
        self.assertNotIn("extra_vars", installer)
        self.assertNotIn("synthetic-private-value", result.stdout + result.stderr)
        self.assertEqual(installer["credentials"],
                         ["AIOps Guest SSH", "Command Center NG Codex login"])
        self.assertEqual(sum(event["template"] == JOBS[-1] for event in launches), 1)
        for event in events:
            self.assertTrue(event["arguments"]["validate_certs"] if event["event"] == "launch"
                            else event["validate_certs"])

    def test_wrong_tra_or_installer_user_stops_before_provisioning(self):
        for values in ({"fixture_ccng_user": "other"}, {"fixture_ccng_user": None},
                       {"fixture_prompt": True}, {"claude_agent_user": "other"}):
            with self.subTest(values=values):
                result, events = self.run_play(values)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(events, [])
                self.assertNotIn("synthetic-private-value", result.stdout + result.stderr)

    def test_installer_account_change_during_provisioning_stops_ccng(self):
        result, events = self.run_play({"fixture_changed_user": "other"})
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual([event["template"] for event in events if event["event"] == "launch"], JOBS[:-1])
        self.assertNotIn("synthetic-private-value", result.stdout + result.stderr)

    def test_only_selected_integrations_run_after_core_and_before_ccng(self):
        for linux, zabbix, selected in ((False, False, []), (True, False, [JOBS[2]]),
                                         (False, True, [JOBS[3]])):
            with self.subTest(linux=linux, zabbix=zabbix):
                result, events = self.run_play({"tra_linux_mcp": linux, "tra_zabbix_mcp": zabbix})
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                expected = JOBS[:2] + selected + JOBS[-1:]
                self.assertEqual([(event["event"], event["template"]) for event in events],
                                 [(action, name) for name in expected for action in ("launch", "wait")])

    def test_non_boolean_selections_stop_before_provisioning(self):
        for flag, value in (("tra_linux_mcp", "false"), ("tra_zabbix_mcp", 1)):
            with self.subTest(flag=flag):
                result, events = self.run_play({flag: value})
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(events, [])

    def test_failed_wait_stops_all_later_jobs(self):
        for index, name in enumerate(JOBS):
            with self.subTest(stage=name):
                result, events = self.run_play({"fixture_failure": name})
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual([event["template"] for event in events if event["event"] == "launch"],
                                 JOBS[:index + 1])

    def test_canceled_child_and_launch_failure_are_not_retried(self):
        for mode, status in (("wait", "canceled"), ("launch", "failed")):
            with self.subTest(mode=mode):
                result, events = self.run_play({
                    "fixture_failure": JOBS[1], "fixture_failure_mode": mode,
                    "fixture_status": status})
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual([event["template"] for event in events if event["event"] == "launch"],
                                 JOBS[:2])

    def test_broad_or_empty_target_and_missing_credential_stop_before_launch(self):
        for name in ("all", "tra", "first,second", "first second", "", "tra-aiops-v92"):
            with self.subTest(target=name):
                result, events = self.run_play({"aiops_tra_vm_name": name})
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(events, [])
        result, events = self.run_play(env={"CONTROLLER_OAUTH_TOKEN": ""})
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(events, [])

    def test_wrong_prerequisite_target_stops_before_runtime_launch(self):
        result, events = self.run_play({"fixture_target": "another-aap-v901"})
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(events, [])
        result, events = self.run_play(env={"AAP_HOSTNAME": "https://aap99.v92.example.invalid",
                                            "AAP_TOKEN": "fixture"})
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(events, [])

    def test_pinned_setup_download_checks_bytes_only_for_runtime(self):
        plays = yaml.safe_load((ROOT / "playbooks/aap-infra.yml").read_text())
        source = next(task for task in plays[0]["tasks"]
                      if task["name"] == "Prepare the shared TRA source only for the selected runtime guest")
        fetch = source["block"][-1]
        args = fetch["ansible.builtin.get_url"]
        self.assertRegex(fetch["vars"]["aiops_setup_commit"], "^[0-9a-f]{40}$")
        self.assertRegex(args["checksum"], "^sha256:[0-9a-f]{64}$")
        self.assertIn("/contents/playbooks/tasks/tra-common.yml?ref={{ aiops_setup_commit }}", args["url"])
        self.assertEqual(args["headers"]["Accept"], "application/vnd.github.raw+json")
        self.assertEqual(args["unredirected_headers"], ["Authorization"])
        self.assertFalse(args["use_netrc"])
        self.assertTrue(args["validate_certs"])
        self.assertEqual(args["mode"], "0600")

        # Substitute a local source and digest to exercise real get_url without GitHub.
        fixture = self.work / "source.yml"
        fixture.write_text("---\n[]\n")
        args["url"] = fixture.as_uri()
        args["checksum"] = "sha256:" + hashlib.sha256(fixture.read_bytes()).hexdigest()
        private = self.work / "private"
        private.mkdir()
        owner = self.work / "owner"
        access = owner / "credentials/access.yml"
        access.parent.mkdir(parents=True)
        access.write_text("tra_service_user: fixture-agent\n")
        values = {"usecase_secrets_dir": str(private),
                  "vaulted_aiops_tra_service_user": "fixture-agent",
                  "autodeploy_secrets_dir": str(owner),
                  "autodeploy_vault": {"vaulted_github_token_setup_agentic_dev_environment": "fixture"},
                  "aiops_infra_rhel_vms": [{"name": self.values["aiops_tra_vm_name"]}]}
        self.inventory.write_text("localhost ansible_connection=local\n[tra]\ntra-aiops-v91\n")
        owner_tasks = [task for task in plays[0]["tasks"] if task["name"] in {
            "Require a regular AutoDeploy access file in the owner checkout",
            "Load the protected AutoDeploy accounts and authorized keys"}]
        play = [{**plays[0], "tasks": [*owner_tasks, source]}]
        output = private / "tra-common.yml"
        result, _ = self.run_play(values, play=play)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse(output.exists())
        inputs = private / "inventory/group_vars"
        inputs.mkdir(parents=True)
        (private / "credentials").mkdir()
        # A file in the use case must never substitute for the owner's file.
        (private / "credentials/access.yml").write_text("{}\n")
        account = inputs / "claude_tra.yml"
        account.write_text("claude_agent_user: other\n")
        result, _ = self.run_play(values, play=play, tags="aiops_tra_prepare")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(output.exists())
        account.write_text('claude_agent_user: "{{ aiops_tra_service_user }}"\n')
        access.unlink()
        result, _ = self.run_play(values, play=play, tags="aiops_tra_prepare")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(output.exists())
        access.symlink_to(private / "credentials/access.yml")
        result, _ = self.run_play(values, play=play, tags="aiops_tra_prepare")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(output.exists())
        access.unlink()
        access.write_text("tra_service_user: fixture-agent\n")
        result, _ = self.run_play(values, play=play, tags="aiops_tra_prepare")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(output.read_bytes(), fixture.read_bytes())
        output.unlink()
        fixture.write_text("unexpected content")
        result, _ = self.run_play(values, play=play, tags="aiops_tra_prepare")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(output.exists())

    def test_tagged_guest_requires_the_correct_host_and_home_before_shared_setup(self):
        plays = yaml.safe_load((ROOT / "playbooks/aap-infra.yml").read_text())
        prepare = next(play for play in plays if play["name"] == "Let the TRA reach the target AAP's MCP server")
        tasks = prepare["tasks"]
        # Exercise the real controller loader and pass its values to the TRA.
        source_block = next(task for task in plays[0]["tasks"]
                            if task["name"] == "Prepare the shared TRA source only for the selected runtime guest")
        loader = next(task for task in source_block["block"] if "ansible.builtin.include_vars" in task)
        access_loader = next(task for task in plays[0]["tasks"]
                             if task["name"] == "Load the protected AutoDeploy accounts and authorized keys")
        load_play = {**plays[0], "tasks": [access_loader, loader]}
        # Keep the actual guards and include. Replace all remote facts
        # with fixture data and the shared tasks with an unprivileged marker.
        prepare["tasks"] = [task for task in tasks if task["name"] in {
            "Require the selected RHEL TRA and a pinned Claude release",
            "Keep the existing TRA account and home",
            "Apply the verified shared TRA tasks on the selected guest"}]
        self.assertTrue(prepare["become"])
        prepare["become"] = False
        self.inventory.write_text("[tra]\ntra-aiops-v91 ansible_connection=local\n")
        source = self.work / "inventory-source"
        owner = self.work / "owner"
        access = owner / "credentials/access.yml"
        access.parent.mkdir(parents=True)
        access.write_text("tra_admin: {name: fixture-admin}\ntra_service_user: fixture-agent\n")
        wrapper = yaml.safe_load((ROOT / "playbooks/deploy-infrastructure.yml").read_text())
        routing = next(task for task in wrapper[0]["tasks"][1]["block"]
                       if task["name"] == "Write only routing context for the native child")
        variables = {"aiops_owner_scratch": {"path": str(owner)}, "aiops_input_scratch": {"path": str(source)},
                     "aiops_matching_owners": ["fixture-owner"], "usecase_target_aap": self.values["usecase_target_aap"],
                     "deployment_version": "v91"}
        context = json.loads(Templar(loader=DataLoader(), variables=variables).template(
            trust_as_template(routing["ansible.builtin.copy"]["content"])))
        inputs = source / "inventory/group_vars"
        inputs.mkdir(parents=True)
        (inputs / "claude_tra.yml").write_text(yaml.safe_dump({
            "claude_agent_user": "fixture-agent",
            "claude_release": {"url": "https://example.invalid/claude", "sha256": "a" * 64}}))
        marker = self.work / "applied"
        (source / "tra-common.yml").write_text(yaml.safe_dump([{
            "name": "Read the controller's synthetic AutoDeploy access settings",
            "ansible.builtin.include_vars": {"file": "{{ autodeploy_secrets_dir }}/credentials/access.yml",
                                             "name": "fixture_access"}}, {
            "name": "Record synthetic common task execution",
            "ansible.builtin.copy": {"content": "{{ agentic_user }} {{ agentic_home }} {{ fixture_access.tra_admin.name }}",
                                     "dest": str(marker), "mode": "0600"}}]))
        for hostname, home, allowed in (("other", "/home/fixture-agent", False),
                                        ("tra-aiops-v91", "/other", False),
                                        ("tra-aiops-v91", "/home/fixture-agent", True)):
            with self.subTest(host=hostname, home=home):
                facts = {"hostname": hostname, "distribution": "RedHat", "distribution_major_version": "9",
                         "architecture": "x86_64", "getent_passwd": {"fixture-agent": ["x", "1000", "1000", "", home]}}
                result, _ = self.run_play({**context, "ansible_facts": facts, "vaulted_aiops_tra_service_user": "fixture-agent"},
                                          play=[load_play, prepare], tags="aiops_tra_prepare")
                self.assertEqual(result.returncode == 0, allowed, result.stdout + result.stderr)
                self.assertEqual(marker.exists(), allowed)
        expected = yaml.safe_load((inputs / "claude_tra.yml").read_text())["claude_agent_user"]
        self.assertEqual(marker.read_text(), f"{expected} /home/{expected} fixture-admin")

    def test_full_infra_leaves_tra_for_the_control_job_and_skips_early_connection(self):
        plays = yaml.safe_load((ROOT / "playbooks/aap-infra.yml").read_text())
        create = next(play for play in plays if play["name"] == "Deploy the selected RHEL guests through shared Base jobs")
        expression = create["vars"]["aiops_shared_vms"]
        values = {"aiops_tra_vm_name": "demo-tra-v901", "ansible_run_tags": ["all"],
                  "aiops_infra_rhel_vms": [
                      {"name": "demo-tra-v901"}, {"name": "demo-test-v901"}]}
        rendered = Templar(loader=DataLoader(), variables=values).template(trust_as_template(expression))
        self.assertEqual(rendered, [{"name": "demo-test-v901"}])
        values["ansible_run_tags"] = ["aiops_tra_prepare"]
        rendered = Templar(loader=DataLoader(), variables=values).template(trust_as_template(expression))
        self.assertEqual(rendered, [{"name": "demo-tra-v901"}])
        prepare = next(play for play in plays if play["name"] == "Let the TRA reach the target AAP's MCP server")
        # A harmless failing assertion proves native default tag selection skips
        # this guest play before the standalone provisioning job can run.
        guard = {key: prepare[key] for key in ("name", "tags")}
        guard.update(hosts="localhost", connection="local", gather_facts=False,
                     tasks=[{"name": "Reject an early TRA connection",
                             "ansible.builtin.assert": {"that": False}}])
        result, events = self.run_play(play=[guard])
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(events, [])


if __name__ == "__main__":
    unittest.main()
