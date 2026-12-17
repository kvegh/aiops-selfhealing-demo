"""Execute the TRA control playbook with native Ansible and synthetic jobs.

The small controller action substitutes record child launches instead of calling
AAP. They test parent target/order/failure behavior, not controller API/RBAC.
Reason/dependencies: README.md#tra-control-source-tests. No managed host,
credential source, network service or provider is contacted.
"""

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
from ansible.plugins.lookup import LookupBase
class LookupModule(LookupBase):
    def run(self, terms, variables=None, **kwargs):
        if terms[0] == 'job_templates':
            return [dict(id=10, extra_vars={'usecase_target_aap': variables.get('fixture_target', variables['usecase_target_aap'])},
                         ask_tags_on_launch=True, survey_enabled=True, job_tags='', skip_tags='')]
        return [dict(spec=[dict(variable='deployment_version')])]
""")
        (collection / "galaxy.yml").write_text(
            "namespace: ansible\nname: controller\nversion: 0.0.0\n")
        self.inventory = self.work / "inventory"
        self.inventory.write_text("localhost ansible_connection=local\n")
        self.log = self.work / "events.json"
        self.values = {
            "fixture_log": str(self.log),
            "aiops_tra_vm_name": "demo-tra-v901",
            "usecase_target_aap": "demo-aap-v901",
        }
        self.env = {
            **os.environ,
            "ANSIBLE_COLLECTIONS_PATH": str(self.work / "collections"),
            "ANSIBLE_LOCAL_TEMP": str(self.work / "ansible-tmp"),
            "ANSIBLE_NOCOLOR": "1",
            "CONTROLLER_HOST": "https://aap.example.invalid",
            "CONTROLLER_OAUTH_TOKEN": "synthetic-fixture-token",
        }

    def run_play(self, values=None, env=None, play=None):
        self.log.unlink(missing_ok=True)
        variables = self.work / "vars.json"
        variables.write_text(json.dumps({**self.values, **(values or {})}))
        path = ROOT / "playbooks/deploy-tra.yml"
        if play is not None:
            path = self.work / "play.yml"
            path.write_text(yaml.safe_dump(play, sort_keys=False))
        result = subprocess.run(
            ["ansible-playbook", "-i", str(self.inventory), str(path),
             "-e", "@" + str(variables)],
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
        self.assertEqual(launches[0]["arguments"]["extra_vars"], {"deployment_version": "v901"})
        self.assertEqual(launches[0]["arguments"]["tags"], "aiops_tra_prepare")
        self.assertNotIn("extra_vars", launches[1]["arguments"])
        ccng = launches[2]["arguments"]
        self.assertEqual(ccng["inventory"], "AIOps Inventory")
        self.assertEqual(ccng["limit"], "tra")
        self.assertEqual(ccng["credentials"],
                         ["AIOps Guest SSH", "Command Center NG Codex login"])
        self.assertEqual(sum(event["template"] == JOBS[-1] for event in launches), 1)
        for event in events:
            self.assertTrue(event["arguments"]["validate_certs"] if event["event"] == "launch"
                            else event["validate_certs"])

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
        for name in ("all", "tra", "first,second", "first second", ""):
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
