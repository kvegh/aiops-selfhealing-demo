"""Run the owning entry with native Ansible, generic archives and a safe child.

Only remote archive transfer is replaced. Actual unpacking, protected input
loading, inventory resolution, child invocation and cleanup run locally. This
checks the job boundary, not deployment to AAP or managed guests.
"""

import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest

import yaml


ROOT = Path(__file__).resolve().parents[1]
DOWNLOAD = '''
import json
from pathlib import Path
import shutil
from ansible.plugins.action import ActionBase

class ActionModule(ActionBase):
    def run(self, tmp=None, task_vars=None):
        result = super().run(tmp, task_vars)
        args = self._task.args
        own = '/example/aiops-private/' in args['url']
        expected = 'synthetic-own-reader' if own else 'synthetic-base-reader'
        if (args['url_password'] != expected or not args['force_basic_auth']
                or args['unredirected_headers'] != ['Authorization']
                or args['use_netrc'] or args['mode'] != '0600'):
            return dict(failed=True, msg='Synthetic protected download contract failed')
        log = Path(task_vars['fixture_downloads'])
        events = json.loads(log.read_text()) if log.exists() else []
        events.append(dict(own=own, destination=args['dest']))
        log.write_text(json.dumps(events))
        if task_vars.get('fixture_download_failure') == ('own' if own else 'base'):
            return dict(failed=True, msg='Synthetic download failure')
        source = task_vars['fixture_own_archive' if own else 'fixture_owner_archive']
        shutil.copyfile(source, args['dest'])
        Path(args['dest']).chmod(0o600)
        return dict(changed=True, dest=args['dest'])
'''


class InfrastructureEntryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='aiops-entry-test-')
        self.addCleanup(temporary.cleanup)
        self.work = Path(temporary.name)
        self.scratch = self.work / 'scratch'
        self.scratch.mkdir()
        self.unrelated = self.scratch / 'unrelated.aiops-owner'
        self.unrelated.mkdir()
        (self.unrelated / 'keep').write_text('preserve')
        plugins = self.work / 'actions'
        plugins.mkdir()
        (plugins / 'fixture_archive.py').write_text(DOWNLOAD)
        self.env = {**os.environ, 'ANSIBLE_ACTION_PLUGINS': str(plugins),
                    'ANSIBLE_LOCAL_TEMP': str(self.work / 'ansible-tmp'),
                    'ANSIBLE_NOCOLOR': '1', 'TMPDIR': str(self.scratch)}
        self.downloads = self.work / 'downloads.json'
        self.child_result = self.work / 'child.json'
        self.values = {
            'cac_repository': 'example/base-private', 'cac_repository_ref': 'main',
            'aiops_cac_repository': 'example/aiops-private', 'aiops_cac_repository_ref': 'main',
            'usecase_target_aap': 'aap27-v91', 'deployment_version': 'v91',
            'counter_git_username': 'fixture-reader', 'counter_git_token': 'synthetic-base-reader',
            'fixture_downloads': str(self.downloads),
        }
        source = yaml.safe_load((ROOT / 'playbooks/deploy-infrastructure.yml').read_text())
        for task in source[0]['tasks'][1]['block']:
            if 'ansible.builtin.get_url' in task:
                task['fixture_archive'] = task.pop('ansible.builtin.get_url')
        self.playbook = self.work / 'deploy-infrastructure.yml'
        self.playbook.write_text(yaml.safe_dump(source, sort_keys=False))
        self.password = self.work / 'outer-vault-password'
        self.password.write_text('synthetic-vault-password')
        self.password.chmod(0o600)
        encrypted = subprocess.run(
            ['ansible-vault', 'encrypt_string', '--vault-id', 'cac@' + str(self.password),
             '--name', 'fixture_shared_pat', 'synthetic-own-reader'],
            env=self.env, capture_output=True, text=True, timeout=30, check=True).stdout
        self.shared = encrypted + yaml.safe_dump({
            'vaulted_github_token_aiops_selfhealing_demo_secrets': '{{ fixture_shared_pat }}',
            'vaulted_cac_vault_password': 'synthetic-vault-password',
            'fixture_child_result': str(self.child_result),
            'vaulted_linux_login': 'synthetic-ssh-key-canary',
        })
        child = [{
            'name': 'Safe native child boundary', 'hosts': 'localhost',
            'connection': 'local', 'gather_facts': False, 'tags': ['always'],
            'tasks': [
                {'name': 'Read protected password metadata', 'ansible.builtin.stat': {
                    'path': '{{ usecase_secrets_dir }}/cac-password'}, 'register': 'password_stat'},
                {'name': 'Read protected context metadata', 'ansible.builtin.stat': {
                    'path': '{{ usecase_secrets_dir }}/context.json'}, 'register': 'context_stat'},
                {'name': 'Require actual owner inventory and decrypted shared input',
                 'ansible.builtin.assert': {'that': [
                     "aiops_owner_name == 'fixture-owner'",
                     "hostvars[usecase_target_aap].vm_hypervisor == aiops_owner_name",
                     "hostvars[aiops_owner_name].owner_setting == 'from-host-vars'",
                     "vaulted_github_token_aiops_selfhealing_demo_secrets == 'synthetic-own-reader'",
                     "password_stat.stat.mode == '0600'", "context_stat.stat.mode == '0600'",
                     "deployment_version == 'v91'"], 'quiet': True}},
                {'name': 'Record only synthetic routing outcome', 'ansible.builtin.copy': {
                    'content': "{{ {'tags': ansible_run_tags, 'target': usecase_target_aap} | to_json }}",
                    'dest': '{{ fixture_child_result }}', 'mode': '0600'}},
                {'name': 'Exercise a child execution failure', 'ansible.builtin.fail': {
                    'msg': 'Synthetic child failure'}, 'when': 'fixture_child_fail | default(false)'},
            ],
        }]
        actual = yaml.safe_load((ROOT / 'playbooks/aap-infra.yml').read_text())[0]['tasks']
        names = ['Load the AutoDeploy vault (SSH key, GoDaddy token, activation key)',
                 'Require the selected AAP and its exact inventory owner',
                 'Keep the SSH key inside the private invocation directory',
                 'Write the SSH private key']
        child[0]['tasks'] = [next(task for task in actual if task.get('name') == name)
                             for name in names] + child[0]['tasks']
        child[0]['tasks'].append({'name': 'Require the owned private key location',
                                 'ansible.builtin.assert': {'that': [
                                     "aiops_infra_ssh_key.path == usecase_secrets_dir ~ '/infra-ssh-key'"]}})
        (self.work / 'aap-infra.yml').write_text(yaml.safe_dump(child, sort_keys=False))

    def archives(self, owners=None, child_fail=False):
        owner = self.work / 'owner-source'
        (owner / 'credentials').mkdir(parents=True)
        (owner / 'credentials/all_creds.yml').write_text(
            self.shared + yaml.safe_dump({'fixture_child_fail': child_fail}))
        (owner / 'cmdb_state.yml').write_text(yaml.safe_dump({'hypervisors': owners if owners is not None else {
            'fixture-owner': {'vms': {'aap27-v91': {'kind': 'aap'}}}}}))
        (owner / 'inventory/host_vars').mkdir(parents=True)
        (owner / 'inventory/hosts.yml').write_text(yaml.safe_dump({'all': {'children': {
            'hypervisors': {'hosts': {'fixture-owner': {}}},
            'aap_vms': {'hosts': {'aap27-v91': {'vm_hypervisor': 'fixture-owner'}}},
        }}}))
        (owner / 'inventory/host_vars/fixture-owner.yml').write_text('owner_setting: from-host-vars\n')
        own = self.work / 'own-source'
        own.mkdir()
        (own / 'fixture.yml').write_text('synthetic: true\n')
        for name, directory in [('owner', owner), ('own', own)]:
            archive = self.work / (name + '.tar.gz')
            with tarfile.open(archive, 'w:gz') as output:
                output.add(directory, arcname='repository')
            self.values['fixture_' + name + '_archive'] = str(archive)

    def run_entry(self, extra=None, tags=None, skip_tags=None):
        variables = self.work / 'vars.json'
        variables.write_text(json.dumps({**self.values, **(extra or {})}))
        argv = ['ansible-playbook', '-i', 'localhost,', str(self.playbook),
                '--vault-id', 'cac@' + str(self.password), '-e', '@' + str(variables)]
        if tags:
            argv += ['--tags', tags]
        if skip_tags:
            argv += ['--skip-tags', skip_tags]
        result = subprocess.run(argv, env=self.env, capture_output=True, text=True,
                                timeout=60, check=False)
        self.assertEqual(list(self.scratch.iterdir()), [self.unrelated], result.stdout + result.stderr)
        self.assertEqual((self.unrelated / 'keep').read_text(), 'preserve')
        self.assertNotIn('synthetic-own-reader', result.stdout + result.stderr)
        self.assertNotIn('synthetic-base-reader', result.stdout + result.stderr)
        self.assertNotIn('synthetic-ssh-key-canary', result.stdout + result.stderr)
        return result

    def test_native_child_reads_real_owner_inventory_and_vault_then_cleanup(self):
        self.archives()
        result = self.run_entry()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(self.child_result.read_text()), {'tags': ['all'], 'target': 'aap27-v91'})
        self.assertEqual([x['own'] for x in json.loads(self.downloads.read_text())], [False, True])

    def test_narrow_preparation_keeps_checks_and_only_requested_tag(self):
        self.archives()
        result = self.run_entry(tags='aiops_tra_prepare')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(self.child_result.read_text())['tags'], ['aiops_tra_prepare'])

    def test_frontend_auth_keeps_its_existing_narrow_tag(self):
        self.archives()
        result = self.run_entry(tags='aiops_frontend_auth')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(self.child_result.read_text())['tags'], ['aiops_frontend_auth'])

    def test_child_failure_cleans_both_checkouts(self):
        self.archives(child_fail=True)
        result = self.run_entry()
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(self.child_result.exists())

    def test_missing_owner_fails_before_own_checkout_or_child(self):
        self.archives(owners={'other-owner': {'vms': {}}})
        result = self.run_entry()
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.child_result.exists())
        self.assertEqual(len(json.loads(self.downloads.read_text())), 1)

    def test_ambiguous_owner_fails_before_own_checkout_or_child(self):
        self.archives(owners={name: {'vms': {'aap27-v91': {'kind': 'aap'}}} for name in ['one', 'two']})
        result = self.run_entry()
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.child_result.exists())
        self.assertEqual(len(json.loads(self.downloads.read_text())), 1)

    def test_non_aap_record_fails_before_own_checkout_or_child(self):
        self.archives(owners={'fixture-owner': {'vms': {'aap27-v91': {'kind': 'rhel'}}}})
        result = self.run_entry()
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.child_result.exists())
        self.assertEqual(len(json.loads(self.downloads.read_text())), 1)

    def test_failed_own_download_cleans_allocated_checkouts(self):
        self.archives()
        result = self.run_entry({'fixture_download_failure': 'own'})
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.child_result.exists())
        self.assertEqual(len(json.loads(self.downloads.read_text())), 2)

    def test_receipt_request_is_refused_even_on_narrow_tag_before_download(self):
        result = self.run_entry({'usecase_infra_receipt_file': '/tmp/unsupported'}, tags='aiops_tra_prepare')
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.downloads.exists())

    def test_wrong_version_is_refused_before_download(self):
        result = self.run_entry({'deployment_version': 'v92'})
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.downloads.exists())

    def test_unknown_tag_is_refused_before_download(self):
        result = self.run_entry(tags='arbitrary')
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.downloads.exists())

    def test_skip_tag_cannot_bypass_input_checks(self):
        result = self.run_entry(skip_tags='aiops_tra_prepare')
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.downloads.exists())


if __name__ == '__main__':
    unittest.main()
