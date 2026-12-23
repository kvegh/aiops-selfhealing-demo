"""Execute the TRA control playbook with native Ansible and synthetic jobs.

The small controller action substitutes record child launches instead of calling
AAP. They test parent target/order/failure behavior, not controller API/RBAC.
Reason/dependencies: README.md#tests. No managed host,
credential source, network service or provider is contacted.
"""

import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import yaml


ROOT = Path(__file__).resolve().parents[1]
JOBS = [
    "Deploy TRA",
    "Deploy and publish Command Center NG",
    "AIOps - Configure Linux MCP",
    "AIOps - Configure Zabbix MCP",
]

# This test-only substitute lets the native executor exercise the actual play.
# It never opens a connection. See README.md#tests.
ACTION = r"""
import json
from pathlib import Path
from ansible.plugins.action import ActionBase

class ActionModule(ActionBase):
    _VALID_ARGS = frozenset({
        "job_template", "workflow_template", "organization", "extra_vars",
        "inventory", "limit", "credentials", "tags", "job_id", "job_type",
        "timeout", "wait", "controller_host", "controller_oauthtoken",
        "validate_certs"
    })
    def run(self, tmp=None, task_vars=None):
        result = super().run(tmp, task_vars)
        path = Path(task_vars["fixture_log"])
        events = json.loads(path.read_text()) if path.exists() else []
        args = self._task.args
        launching = self._task.action.endswith(("job_launch", "workflow_launch"))
        if launching:
            name = args.get("job_template") or args["workflow_template"]
            job_id = 100 + sum(event["event"] == "launch" for event in events)
            values = {key: value for key, value in args.items()
                      if key not in {"controller_host", "controller_oauthtoken"}}
            event = {"event": "launch", "template": name, "id": job_id,
                     "workflow": self._task.action.endswith("workflow_launch"),
                     "arguments": values}
            result.update(id=job_id, status="pending", changed=True)
        else:
            launch = next(event for event in events
                          if event["event"] == "launch" and event["id"] == args["job_id"])
            name = launch["template"]
            event = {"event": "wait", "template": name, "id": args["job_id"],
                     "job_type": args.get("job_type", "jobs"),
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
        for folder in ("plugins/action", "plugins/modules", "meta"):
            (collection / folder).mkdir(parents=True)
        for name in ("job_launch", "job_wait", "workflow_launch"):
            (collection / "plugins/action" / (name + ".py")).write_text(ACTION)
            (collection / "plugins/modules" / (name + ".py")).write_text(
                "# Test-only module marker; execution uses the action substitute.\n")
        (collection / "galaxy.yml").write_text(
            "namespace: ansible\nname: controller\nversion: 0.0.0\n")
        self.inventory = self.work / "inventory"
        self.inventory.write_text("localhost ansible_connection=local\n")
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

    def run_play(self, values=None, env=None):
        self.log.unlink(missing_ok=True)
        variables = self.work / "vars.json"
        variables.write_text(json.dumps({**self.values, **(values or {})}))
        command = ["ansible-playbook", "-i", str(self.inventory),
                   str(ROOT / "playbooks/deploy-tra.yml"), "-e", "@" + str(variables)]
        result = subprocess.run(
            command,
            env={**self.env, **(env or {})}, capture_output=True, text=True,
            timeout=30, check=False)
        events = json.loads(self.log.read_text()) if self.log.exists() else []
        return result, events

    def test_exact_order_and_child_inputs(self):
        result, events = self.run_play()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual([(event["event"], event["template"]) for event in events],
                         [(action, name) for name in JOBS for action in ("launch", "wait")])
        # Deploy TRA is a workflow (parallel setup nodes); the others are jobs.
        self.assertEqual([event["workflow"] for event in events if event["event"] == "launch"],
                         [True, False, False, False])
        self.assertEqual([event["job_type"] for event in events if event["event"] == "wait"],
                         ["workflow_jobs", "jobs", "jobs", "jobs"])
        launches = [event["arguments"] for event in events if event["event"] == "launch"]
        self.assertFalse(launches[0]["wait"])
        self.assertEqual(launches[0]["extra_vars"], {"tra_flavour": "aiops"})
        self.assertEqual(launches[1]["extra_vars"], {"tra_vm_name": "tra-aiops-v91"})
        for launch in launches:
            self.assertEqual(launch["organization"], "Default")
            self.assertNotIn("credentials", launch)
            self.assertNotIn("limit", launch)
        for launch in launches[2:]:
            self.assertNotIn("extra_vars", launch)
        for event in events:
            self.assertTrue(event["arguments"]["validate_certs"] if event["event"] == "launch"
                            else event["validate_certs"])

    def test_only_selected_integrations_run_after_tra_and_ccng(self):
        for linux, zabbix, selected in ((False, False, []), (True, False, [JOBS[2]]),
                                         (False, True, [JOBS[3]])):
            with self.subTest(linux=linux, zabbix=zabbix):
                result, events = self.run_play({"tra_linux_mcp": linux, "tra_zabbix_mcp": zabbix})
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                expected = JOBS[:2] + selected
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

    def test_other_gateway_stops_before_launch(self):
        result, events = self.run_play(env={"AAP_HOSTNAME": "https://aap99.v92.example.invalid",
                                            "AAP_TOKEN": "fixture"})
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(events, [])

    def test_infrastructure_no_longer_prepares_the_tra(self):
        text = (ROOT / "playbooks/aap-infra.yml").read_text()
        self.assertNotIn("aiops_tra_prepare", text)
        self.assertNotIn("tra-common.yml", text)
        plays = yaml.safe_load(text)
        self.assertFalse([play for play in plays if play.get("hosts") == "tra"])


if __name__ == "__main__":
    unittest.main()
