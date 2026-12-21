"""Exercise the actual shared-VM caller with native Ansible and synthetic AAP.

Test-only lookup/action substitutes provide Controller responses and record
launches. Native selection, assertions, includes and failure handling execute;
no API, host, credential source or deployed system is contacted.
"""

import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import yaml


ROOT = Path(__file__).resolve().parents[1]
FORMS = {
    'Define new VM': ('AAP Base', 'playbooks/vm-define.yml', [
        'define_vm_name', 'define_vm_hypervisor', 'define_vm_os', 'define_vm_vcpus',
        'define_vm_memory_gib', 'define_vm_disk_gib', 'define_vm_range', 'define_vm_address', 'define_vm_mac']),
    'Deploy defined VMs': ('AutoDeploy', 'playbooks/vm-deploy.yml', ['deploy_vm_name']),
    'Configure RHEL OS': ('AutoDeploy', 'playbooks/vm-setup-rhel.yml', ['vm_names']),
}
LOOKUP = '''
import json
from ansible.plugins.lookup import LookupBase
class LookupModule(LookupBase):
    def run(self, terms, variables=None, **kwargs):
        endpoint = terms[0]
        if endpoint == 'job_templates':
            return variables['fixture_templates']
        if endpoint.startswith('job_templates/'):
            return [variables['fixture_surveys'][endpoint.split('/')[1]]]
        if endpoint == 'inventory_sources':
            return [dict(inventory=20, source='scm', source_path='inventory/',
                         update_on_launch=True, update_cache_timeout=0, source_project=30)]
        if endpoint.startswith('projects/'):
            return [dict(scm_url=variables.get('fixture_repository_url', 'https://github.com/example/base-private.git'),
                         scm_branch='main', scm_update_on_launch=True, scm_update_cache_timeout=0)]
        if endpoint == 'hosts':
            vm = variables['aiops_shared_vm']
            saved = {k:v for k,v in vm.items() if k not in ['name', 'inventory_alias']}
            saved.setdefault('image', '/opt/images/rhel-9.9-x86_64-kvm.qcow2')
            # Base Define adds the guest FQDN from the owner's internal domain.
            saved['fqdn'] = vm['name'] + '.' + variables['aiops_net']['domain']
            if variables.get('fixture_wrong_import'):
                saved['mac'] = '52:54:00:00:00:ff'
            return [dict(id=40, enabled=True, variables=json.dumps(dict(vm_hypervisor='fixture-owner', vm=saved)))]
        if endpoint.startswith('hosts/'):
            return [dict(name='rhel_vms')]
        raise ValueError('Unexpected synthetic Controller endpoint')
'''
ACTION = '''
import json
from pathlib import Path
from ansible.plugins.action import ActionBase
class ActionModule(ActionBase):
    def run(self, tmp=None, task_vars=None):
        result = super().run(tmp, task_vars)
        args = self._task.args
        if self._task.action.endswith('inventory_source_update'):
            name = 'inventory-update'
        else:
            name = next(item['name'] for item in task_vars['fixture_templates'] if item['id'] == int(args['name']))
        path = Path(task_vars['fixture_log'])
        events = json.loads(path.read_text()) if path.exists() else []
        events.append(dict(name=name, extra_vars=args.get('extra_vars'), wait=args['wait'],
                           validate_certs=args['aap_validate_certs']))
        path.write_text(json.dumps(events))
        if task_vars.get('fixture_failure') == name:
            return dict(failed=True, status=task_vars.get('fixture_status', 'failed'), msg='Synthetic child refusal')
        return dict(changed=True, status='successful', id=100 + len(events))
'''


class SharedVmJobTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='aiops-shared-vm-test-')
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        collection = self.work / 'collections/ansible_collections/ansible/controller'
        for folder in ['plugins/action', 'plugins/modules', 'plugins/lookup']:
            (collection / folder).mkdir(parents=True)
        (collection / 'galaxy.yml').write_text('namespace: ansible\nname: controller\nversion: 0.0.0\n')
        for name in ['job_launch', 'inventory_source_update']:
            (collection / 'plugins/action' / (name + '.py')).write_text(ACTION)
            (collection / 'plugins/modules' / (name + '.py')).write_text('# Test-only marker.\n')
        (collection / 'plugins/lookup/controller_api.py').write_text(LOOKUP)
        self.log = self.work / 'events.json'
        self.guests = [
            dict(name='fixture-tra-v91', inventory_alias='tra', mac='52:54:00:00:00:11',
                 ip='192.0.2.61', vcpus=4, memory_mib=8192, disk_size='40G'),
            dict(name='fixture-test-v91', mac='52:54:00:00:00:12',
                 ip='192.0.2.62', vcpus=2, memory_mib=4096, disk_size='20G'),
        ]
        templates = []
        surveys = {}
        for number, (name, (inventory, playbook, inputs)) in enumerate(FORMS.items(), 1):
            templates.append(dict(id=number, name=name, summary_fields={
                'project': {'name': 'AAP Base'}, 'inventory': {'name': inventory}},
                playbook=playbook, job_type='run', limit='', scm_branch='', job_tags='', skip_tags='',
                job_slice_count=1, allow_simultaneous=False, ask_variables_on_launch=False,
                ask_inventory_on_launch=False, ask_limit_on_launch=False, survey_enabled=True,
                extra_vars=yaml.safe_dump({'cac_repository': 'example/base-private', 'cac_repository_ref': 'main'})
                if number == 1 else '{}'))
            surveys[str(number)] = {'spec': [dict(variable=field, default='') for field in inputs]}
        for question in surveys['1']['spec']:
            if question['variable'] == 'define_vm_range':
                question['choices'] = 'base - 192.0.2.10-192.0.2.19\naiops - 192.0.2.60-192.0.2.69'
        self.values = dict(
            fixture_log=str(self.log), fixture_templates=templates, fixture_surveys=surveys,
            aiops_infra_rhel_vms=self.guests, aiops_tra_vm_name=self.guests[0]['name'],
            aiops_owner_name='fixture-owner', aiops_infra_network='internal', aiops_infra_vm_dir='/opt/vms',
            cac_repository='example/base-private', cac_repository_ref='main',
            aiops_user='fixture-user', aiops_net={'domain': 'fixture.internal'},
            # The first play derives this login from the job's AAP credential.
            aiops_base_login=dict(host='https://aap.example.invalid', aap_token='synthetic-token', verify_ssl=True))
        self.env = {**os.environ, 'ANSIBLE_COLLECTIONS_PATH': str(self.work / 'collections'),
                    'ANSIBLE_LOCAL_TEMP': str(self.work / 'ansible-tmp'), 'ANSIBLE_NOCOLOR': '1',
                    'AAP_HOSTNAME': 'https://aap.example.invalid', 'AAP_TOKEN': 'synthetic-token'}

    def run_shared(self, extra=None, tags=None, existing=None):
        self.log.unlink(missing_ok=True)
        inventory = {'all': {'children': {}}}
        if existing is not None:
            inventory['all']['children']['rhel_vms'] = {'hosts': {self.guests[1]['name']: {
                'vm_hypervisor': 'fixture-owner', 'vm': existing}}}
        inventory_path = self.work / 'inventory.yml'
        inventory_path.write_text(yaml.safe_dump(inventory))
        values_path = self.work / 'vars.json'
        values_path.write_text(json.dumps({**self.values, **(extra or {})}))
        plays = yaml.safe_load((ROOT / 'playbooks/aap-infra.yml').read_text())
        play = copy.deepcopy(next(item for item in plays if item['name'] == 'Deploy the selected RHEL guests through shared Base jobs'))
        first_play = plays[0]
        # Execute the real alias setup before the actual shared caller: runtime
        # connection hosts must not be mistaken for existing Git definitions.
        names = ['Remember the saved inventory before adding connection aliases', 'Add the RHEL VMs']
        play['pre_tasks'] = [copy.deepcopy(next(task for task in first_play['tasks'] if task.get('name') == name))
                             for name in names]
        for task in play['tasks'][0]['block']:
            for action in ['ansible.builtin.import_tasks', 'ansible.builtin.include_tasks']:
                if action in task:
                    task[action] = str(ROOT / 'playbooks' / task[action])
        path = self.work / 'play.yml'
        path.write_text(yaml.safe_dump([play], sort_keys=False))
        argv = ['ansible-playbook', '-i', str(inventory_path), str(path), '-e', '@' + str(values_path)]
        if tags:
            argv += ['--tags', tags]
        result = subprocess.run(argv, env=self.env, capture_output=True, text=True, timeout=30, check=False)
        events = json.loads(self.log.read_text()) if self.log.exists() else []
        return result, events

    def test_full_path_preserves_fixed_guest_and_never_provisions_tra(self):
        result, events = self.run_shared()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual([x['name'] for x in events], ['Define new VM', 'inventory-update', 'Deploy defined VMs', 'Configure RHEL OS'])
        define = events[0]['extra_vars']
        self.assertEqual(define['define_vm_name'], self.guests[1]['name'])
        self.assertEqual(define['define_vm_mac'], self.guests[1]['mac'])
        self.assertEqual(define['define_vm_address'], self.guests[1]['ip'])
        self.assertEqual(define['define_vm_range'], 'aiops - 192.0.2.60-192.0.2.69')
        self.assertEqual(define['define_vm_memory_gib'], '4')
        self.assertEqual(define['define_vm_disk_gib'], '20')
        self.assertEqual(events[2]['extra_vars'], {'deploy_vm_name': self.guests[1]['name']})
        self.assertEqual(events[3]['extra_vars'], {'vm_names': self.guests[1]['name']})
        self.assertTrue(all(x['wait'] and x['validate_certs'] for x in events))

    def test_runtime_path_provisions_only_saved_tra(self):
        result, events = self.run_shared(tags='aiops_tra_prepare')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(events[0]['extra_vars']['define_vm_name'], self.guests[0]['name'])
        self.assertEqual(events[0]['extra_vars']['define_vm_mac'], self.guests[0]['mac'])
        self.assertEqual(events[2]['extra_vars'], {'deploy_vm_name': self.guests[0]['name']})
        self.assertEqual(events[3]['extra_vars'], {'vm_names': self.guests[0]['name']})

    def test_frontend_tag_never_runs_shared_vm_jobs(self):
        result, events = self.run_shared(tags='aiops_frontend_auth')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(events, [])

    def test_matching_existing_guest_is_reused_and_import_is_refreshed(self):
        guest = {k:v for k,v in self.guests[1].items() if k != 'name'}
        guest['image'] = '/opt/images/rhel-9.9-x86_64-kvm.qcow2'
        guest['fqdn'] = self.guests[1]['name'] + '.fixture.internal'
        result, events = self.run_shared(existing=guest)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual([x['name'] for x in events], ['inventory-update', 'Deploy defined VMs', 'Configure RHEL OS'])

    def test_conflicting_existing_guest_stops_before_any_shared_mutation(self):
        guest = {k:v for k,v in self.guests[1].items() if k != 'name'}
        guest.update(image='/opt/images/rhel-9.9-x86_64-kvm.qcow2', mac='52:54:00:00:00:ff')
        result, events = self.run_shared(existing=guest)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(events, [])

    def test_wrong_import_stops_before_create(self):
        result, events = self.run_shared({'fixture_wrong_import': True})
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual([x['name'] for x in events], ['Define new VM', 'inventory-update'])

    def test_missing_mac_or_guest_selector_admission_stops_before_mutation(self):
        for number, field in [('1', 'define_vm_mac'), ('2', 'deploy_vm_name')]:
            with self.subTest(field=field):
                surveys = copy.deepcopy(self.values['fixture_surveys'])
                surveys[number]['spec'] = [q for q in surveys[number]['spec'] if q['variable'] != field]
                result, events = self.run_shared({'fixture_surveys': surveys})
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(events, [])

    def test_wrong_owner_repository_stops_before_mutation(self):
        result, events = self.run_shared({'fixture_repository_url': 'https://github.com/example/other.git'})
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(events, [])

    def test_each_failed_shared_stage_stops_later_stages_without_retry(self):
        order = ['Define new VM', 'inventory-update', 'Deploy defined VMs', 'Configure RHEL OS']
        for index, name in enumerate(order):
            with self.subTest(name=name):
                result, events = self.run_shared({'fixture_failure': name})
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual([x['name'] for x in events], order[:index + 1])


if __name__ == '__main__':
    unittest.main()
