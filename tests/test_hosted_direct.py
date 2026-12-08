"""Offline protocol fixtures only; never execute Codex or model inference."""
import argparse
import copy
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from bench import hosted_direct as direct
from bench.data import canonical, digest
from bench.native_codex import NativeError
from test_plugin_eval import fixture


FAKE = r'''#!/usr/bin/env python3
import json, sys
from pathlib import Path
root = Path(__file__).parent
mode = (root / 'mode').read_text()
with (root/'launches').open('a') as log: log.write(json.dumps(sys.argv[1:])+'\n')
assert '--no-daemon' in sys.argv
assert sys.argv[-3:] == ['app-server', '--listen', 'stdio://']
config = dict(web_search='disabled', model_provider='openai', model_reasoning_effort='medium',
              service_tier='default', approval_policy='never', sandbox_mode='read-only',
              model='gpt-6.1-sol', features={f: False for f in ('apps','plugins','shell_tool','unified_exec','multi_agent')},
              mcp_servers={'Ambient':dict(command='SECRET',env={'TOKEN':'SECRET'})})
for index, arg in enumerate(sys.argv):
    if arg != '-c': continue
    key, raw = sys.argv[index+1].split('=', 1)
    val = json.loads(raw)
    parts = key.split('.')
    parent = config
    for part in parts[:-1]: parent = parent.setdefault(part, {})
    parent[parts[-1]] = val
if mode == 'scope': config['features']['shell_tool'] = True
if mode == 'ambient': config['mcp_servers']['Ambient']['enabled'] = True
if mode == 'unified-default': config['features']['unified_exec'] = True
thread, turn = 'thread-1', 0
plugin = config['mcp_servers'].get('intent_sift_test',{}).get('enabled') is True

def emit(value): print(json.dumps(value),flush=True)
def event(method, **params): emit(dict(method=method,params=params))
for line in sys.stdin:
    req=json.loads(line)
    with (root/'requests').open('a') as log: log.write(json.dumps(req)+'\n')
    if 'id' not in req: continue
    method, p = req['method'], req.get('params',{})
    result={}
    if method=='initialize':
        event('configWarning',summary='SECRET',details='SECRET')
        event('remoteControl/status/changed', status='active' if mode=='remote' else 'disabled',
              environmentId=None,installationId=None,serverName=None)
        reason = {'routing-ready':'workspaceRoutingReady', 'auth-event':'workspaceRoutingReady',
                  'auth-changed':'credentialsChanged', 'auth-unknown':'unknown',
                  'auth-malformed':['workspaceRoutingReady']}.get(mode)
        event('account/updated',authMode='apiKey' if mode=='auth-event' else 'chatgpt',planType='SECRET',reason=reason)
        if mode=='unknown': event('unknown/notification',private='SECRET')
    if method=='config/read': result={'config':config}
    elif method=='account/read': result={'account':{'type':'apiKey' if mode=='auth' else 'chatgpt','email':'SECRET'}}
    elif method=='model/list': result={'data':[{'model':config['model'],'supportedReasoningEfforts':[{'reasoningEffort':'medium'}]}]}
    elif method=='skills/list':
        cwd=p['cwds'][0]
        skill=Path(cwd)/'.agents/skills/intent-sift/SKILL.md'
        skills=[dict(name='unrelated-SECRET',path='/SECRET/unrelated',scope='user',enabled=True)]
        if skill.is_file(): skills.append(dict(name='intent-sift',path=str(skill),scope='repo',enabled=True))
        if mode=='skill-missing': skills=skills[:1]
        if mode=='skill-disabled' and len(skills)>1: skills[-1]['enabled']=False
        if mode=='skill-scope' and len(skills)>1: skills[-1]['scope']='user'
        if mode=='skill-path' and len(skills)>1: skills[-1]['path']='/SECRET/other/SKILL.md'
        if mode=='skill-enabled' and len(skills)>1: skills[-1]['enabled']='true'
        if mode in ('skill-duplicate','skill-contaminated'):
            skills.append(dict(name='intent-sift',path='/SECRET/other/SKILL.md',scope='user',enabled=True))
        if mode=='skill-disabled-ambient':
            skills.append(dict(name='intent-sift',path='/SECRET/disabled',scope='user',enabled=False))
        result=dict(data=[dict(cwd='/SECRET/wrong' if mode=='skill-cwd' else cwd,
                              skills=skills,errors=[dict(message='SECRET')] if mode=='skill-errors' else [])])
        if mode=='skill-no-data': result={}
    elif method=='thread/start':
        result=dict(thread={'id':thread},model=config['model'],modelProvider='openai',
                    approvalPolicy='never',sandbox={'type':'readOnly','networkAccess':mode=='network'},serviceTier='default',
                    reasoningEffort='medium',
                    instructionSources=[{'type':'host','path':'/SECRET/host'}])
        event('thread/started',thread=dict(id=thread))
        event('warning',threadId='wrong' if mode=='warning-binding' else thread,message='SECRET')
        if plugin:
            for status in ('starting','ready'):
                startup=dict(threadId=thread,name='intent_sift_test',status=status,error=None,
                             failureReason=None,environmentId=None,durationMs=0)
                if mode=='startup-alias': startup['server']=startup.pop('name')
                if mode=='startup-failed': startup['status']='failed'
                event('mcpServer/startupStatus/updated',**startup)
    elif method=='turn/start':
        turn+=1
        result={'turn':{'id':str(turn)}}
    emit({'id':req['id'],'result':result})
    if method!='turn/start': continue
    if mode=='reroute':
        event('model/rerouted',threadId=thread,turnId=str(turn),model='other',private='SECRET')
        continue
    if mode=='approval':
        emit(dict(id=900,method='item/commandExecution/requestApproval',params={'secret':'SECRET'}))
        continue
    event('turn/started',threadId=thread,turn={'id':str(turn)})
    event('thread/status/changed',threadId=thread,status=dict(type='active',activeFlags=[]))
    event('turn/moderationMetadata',threadId=thread,turnId='wrong' if mode=='moderation-binding' else str(turn),metadata={'private':'SECRET'})
    if plugin or mode=='tool':
        item=dict(id='call-'+str(turn),type='mcpToolCall',server='intent_sift_test' if plugin else 'Ambient',
                  tool='checkpoint',status='inProgress')
        event('item/started',threadId=thread,turnId=str(turn),item=item)
        item['status']='failed' if mode in ('tool-failed','tool-recover') else 'completed'
        event('item/completed',threadId=thread,turnId=str(turn),item=item)
        if mode=='tool-recover':
            item=dict(item,id='recovery-'+str(turn),status='inProgress')
            event('item/started',threadId=thread,turnId=str(turn),item=item)
            item['status']='completed'
            event('item/completed',threadId=thread,turnId=str(turn),item=item)
    content=json.dumps({'message':'Which format?' if turn==1 else 'Finished.','questions':['Which format?'] if turn==1 else []})
    if mode=='malformed': content='not JSON'
    if mode=='oversize': content='X'*2048
    item={'id':'answer-'+str(turn),'type':'agentMessage','phase':'final_answer','text':content}
    event('item/completed',threadId=thread,turnId=str(turn),item=item)
    if mode=='route-field':
        event('turn/completed',threadId=thread,turn={'id':str(turn),'status':'completed','modelProvider':'other'})
    else:
        event('turn/completed',threadId=thread,turn={'id':str(turn),'status':'completed'})
    event('thread/status/changed',threadId=thread,status=dict(type='idle'))
'''


class HostedDirectTests(unittest.TestCase):
    def setup_binary(self, directory, mode='ok'):
        root = Path(directory)
        binary = root / 'fake-codex'
        binary.write_text(FAKE)
        binary.chmod(0o700)
        (root / 'mode').write_text(mode)
        return binary

    def requests(self, directory):
        path = Path(directory) / 'requests'
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    def case(self):
        case = fixture()
        case['private']['answers'] = [dict(question='Which format?', answer='CSV')]
        case['later_messages'] = []
        return case

    def test_exact_unused_unique_replies_and_scheduled_order(self):
        case = self.case()
        case['later_messages'] = [dict(after_turn=1, content='Correction'), dict(after_turn=3, content='Later')]
        used = set()
        messages, receipts = direct.continuation(case, 1, [' WHICH   FORMAT? ', 'Which format?', 'Other?'], used)
        self.assertEqual([m['content'] for m in messages], ['CSV', 'Correction'])
        self.assertEqual([r['matched_index'] for r in receipts], [0, None, None])
        self.assertEqual(direct.continuation(case, 2, [], used)[0], [])
        self.assertEqual(direct.continuation(case, 3, [], used)[0][0]['content'], 'Later')
        case['private']['answers'].append(dict(question='which format?', answer='Ambiguous'))
        self.assertEqual(direct.continuation(case, 1, ['Which format?'], set())[1][0]['matched_index'], None)

    def test_turns_no_invented_answer_and_original_checkpoints(self):
        class Fake:
            def __init__(self): self.evidence, self.inputs = {}, []
            def begin(self, skill): return dict(count=1, sha256='source')
            def turn(self, incoming, turn):
                self.inputs.append(copy.deepcopy(incoming))
                return canonical(dict(message='Unknown?', questions=['Unknown?']))
            def close(self): pass
        case = self.case()
        case['later_messages'] = [dict(after_turn=3, content='Correction')]
        server = Fake()
        result = direct.episode(case, 'baseline', server, None, 4)
        self.assertEqual(result['status'], 'ok')
        self.assertEqual(server.inputs[1:3], [[], []])
        self.assertEqual(server.inputs[3][0]['content'], 'Correction')
        self.assertEqual([m['content'] for m in result['transcript'] if m.get('source') == 'scheduled'], ['Correction'])
        self.assertTrue(all(r['matches'][0]['matched_index'] is None for r in result['replies']))
        case['later_messages'] = []
        server = Fake()
        result = direct.episode(case, 'baseline', server, None, 4)
        self.assertEqual(len(server.inputs), 1)
        self.assertEqual(result['stop_reason'], 'no-source-continuation')

    def test_scope_reroute_and_auth_fail_closed_without_readmission(self):
        for mode in ('scope', 'ambient', 'auth', 'reroute', 'approval', 'tool', 'route-field',
                     'remote', 'auth-event', 'auth-changed', 'auth-unknown', 'auth-malformed',
                     'unknown', 'network', 'warning-binding', 'moderation-binding'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                binary = self.setup_binary(directory, mode)
                server = direct.DirectServer(str(binary), direct.MODELS[0], directory, timeout=2)
                result = direct.episode(self.case(), 'baseline', server, None, 4)
                self.assertEqual(result['status'], 'error', result)
                self.assertNotIn('SECRET', canonical(result))
                requests = self.requests(directory)
                if mode in ('scope', 'ambient'):
                    self.assertFalse(any(r['method'] in ('account/read', 'model/list', 'thread/start') for r in requests))
                if mode in ('auth-event', 'auth-changed', 'auth-unknown', 'auth-malformed'):
                    self.assertFalse(any(r['method'] == 'turn/start' for r in requests))
                self.assertLessEqual(sum(r['method'] == 'turn/start' for r in requests), 1)
                with self.assertRaises(NativeError): server.start()
                self.assertEqual(requests, self.requests(directory))
                self.assertIsNone(server.process)

    def test_three_arms_composition_and_private_binding(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            binary = self.setup_binary(directory)
            spec = importlib.util.spec_from_file_location('direct_test_builder', direct.ROOT / 'packaging/build.py')
            builder = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(builder)
            manifest = builder.build(root / 'archives')
            cases = root / 'cases.jsonl'
            case = self.case()
            cases.write_text(canonical(case) + '\n')
            args = argparse.Namespace(codex_bin=str(binary), model=direct.MODELS[0], effort='medium',
                service_tier='default', cases=str(cases), split=case['split'], output=str(root / 'result.jsonl'),
                skill_archive=root / 'archives/intent-sift-skill.zip',
                skill_sha256=manifest['archives']['intent-sift-skill.zip']['sha256'],
                package_archive=root / 'archives/intent-sift-plugin.zip',
                package_sha256=manifest['archives']['intent-sift-plugin.zip']['sha256'],
                arms=list(direct.ARMS), max_turns=4, timeout=2, response_bytes=65536)
            self.assertEqual(direct.run(args), 0)
            rows = [json.loads(line) for line in Path(args.output).read_text().splitlines()]
            self.assertEqual([r['arm'] for r in rows], list(direct.ARMS))
            self.assertEqual(len({r['episode_id'] for r in rows}), 3)
            self.assertEqual(len({r['run_signature'] for r in rows}), 1)
            self.assertEqual(len({canonical(r['native']['instruction_sources']) for r in rows}), 1)
            self.assertEqual([r['actual_native_mcp_calls'] for r in rows], [0, 0, 2])
            self.assertTrue(all(r['native']['effective']['model'] == args.model for r in rows))
            requests = self.requests(directory)
            threads = [r['params'] for r in requests if r['method'] == 'thread/start']
            self.assertEqual(len(threads), 3)
            self.assertTrue(all(t['ephemeral'] and t['approvalPolicy'] == 'never' and t['sandbox'] == 'read-only' for t in threads))
            self.assertEqual(len({t['developerInstructions'] for t in threads}), 1)
            self.assertTrue(all('baseInstructions' not in t for t in threads))
            turns = [r['params'] for r in requests if r['method'] == 'turn/start']
            self.assertEqual(len(turns), 6)
            self.assertEqual([len(t['input']) for t in turns], [1, 1, 2, 1, 2, 1])
            self.assertEqual(len({canonical(t['outputSchema']) for t in turns}), 1)
            self.assertEqual(len({t['input'][0]['text'] for t in turns[::2]}), 1)
            skill_inputs = [t['input'][1] for t in turns if len(t['input']) == 2]
            self.assertTrue(all(s['type'] == 'skill' and s['name'] == 'intent-sift' for s in skill_inputs))
            self.assertTrue(all(s['path'].endswith('/.agents/skills/intent-sift/SKILL.md') for s in skill_inputs))
            self.assertEqual(rows[1]['native']['skill_activation']['sha256'], rows[1]['skill_sha256'])
            self.assertEqual(rows[2]['native']['skill_activation']['sha256'], rows[2]['skill_sha256'])
            self.assertEqual([r['native']['skill_discovery']['exact_skill_discovered'] for r in rows],
                             [False, True, True])
            self.assertTrue(all(r['native']['skill_discovery']['verified'] for r in rows))
            self.assertEqual([r['native']['skill_discovery']['sha256'] for r in rows],
                             [r['skill_sha256'] for r in rows])
            discoveries = [r for r in requests if r['method'] == 'skills/list']
            self.assertEqual(len(discoveries), 3)
            for discovery, thread in zip(discoveries, threads):
                self.assertEqual(discovery['params'], dict(cwds=[thread['cwd']], forceReload=True))
                self.assertLess(requests.index(discovery),
                                next(i for i, r in enumerate(requests)
                                     if r['method'] == 'thread/start' and r['params'] == thread))
            launches = [json.loads(line) for line in (root / 'launches').read_text().splitlines()]
            self.assertTrue(all('--no-daemon' in launch and launch[-3:] == ['app-server', '--listen', 'stdio://']
                                for launch in launches))
            self.assertTrue(all('forced_login_method="chatgpt"' in launch for launch in launches))
            self.assertTrue(all(r['params'] == {'refreshToken': False}
                                for r in requests if r['method'] == 'account/read'))
            self.assertNotEqual(rows[1]['skill_sha256'], rows[2]['skill_sha256'])
            self.assertNotIn('SECRET', Path(args.output).read_text())
            self.assertNotIn(directory, Path(args.output).read_text())
            self.assertEqual(Path(args.output).stat().st_mode & 0o777, 0o600)
            with self.assertRaises(FileExistsError): direct.run(args)

    def test_shell_registry_guard_accepts_auxiliary_unified_default(self):
        with tempfile.TemporaryDirectory() as directory:
            binary = self.setup_binary(directory, 'unified-default')
            server = direct.DirectServer(str(binary), direct.MODELS[0], directory, timeout=2)
            self.assertEqual(direct.episode(self.case(), 'baseline', server, None, 4)['status'], 'ok')

    def test_exact_workspace_routing_ready_account_notification(self):
        for mode in ('ok', 'routing-ready'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                binary = self.setup_binary(directory, mode)
                server = direct.DirectServer(str(binary), direct.MODELS[0], directory, timeout=2)
                result = direct.episode(self.case(), 'baseline', server, None, 4)
                self.assertEqual(result['status'], 'ok', result)
                self.assertTrue(any(r['method'] == 'turn/start' for r in self.requests(directory)))
                self.assertNotIn('SECRET', canonical(result))

    def test_skill_discovery_refuses_before_inference(self):
        modes = ('skill-missing', 'skill-disabled', 'skill-scope', 'skill-path', 'skill-enabled',
                 'skill-duplicate', 'skill-cwd', 'skill-errors', 'skill-no-data')
        for arm in direct.ARMS:
            for mode in (('skill-contaminated', 'skill-cwd', 'skill-errors', 'skill-no-data')
                         if arm == 'baseline' else modes):
                with self.subTest(arm=arm, mode=mode), tempfile.TemporaryDirectory() as directory:
                    binary = self.setup_binary(directory, mode)
                    skill = None
                    if arm != 'baseline':
                        skill = Path(directory) / '.agents/skills/intent-sift/SKILL.md'
                        skill.parent.mkdir(parents=True)
                        skill.write_text('fixture skill')
                    declaration = dict(enabled=True, command='python3', args=['fixture']) if arm == 'plugin' else None
                    server = direct.DirectServer(str(binary), direct.MODELS[0], directory, declaration, timeout=2)
                    result = direct.episode(self.case(), arm, server, skill, 4)
                    self.assertEqual(result['failure']['kind'], 'route_refusal', result)
                    self.assertFalse(any(r['method'] in ('thread/start', 'turn/start')
                                         for r in self.requests(directory)))
                    self.assertNotIn('SECRET', canonical(result))
                    self.assertNotIn(directory, canonical(result))
                    with self.assertRaises(NativeError): server.start()

    def test_disabled_ambient_skill_does_not_contaminate_discovery(self):
        for arm in direct.ARMS:
            with self.subTest(arm=arm), tempfile.TemporaryDirectory() as directory:
                binary = self.setup_binary(directory, 'skill-disabled-ambient')
                skill = None
                if arm != 'baseline':
                    skill = Path(directory) / '.agents/skills/intent-sift/SKILL.md'
                    skill.parent.mkdir(parents=True)
                    skill.write_text('fixture skill')
                server = direct.DirectServer(str(binary), direct.MODELS[0], directory, timeout=2)
                result = direct.episode(self.case(), arm, server, skill, 4)
                self.assertEqual(result['status'], 'ok', result)
                self.assertEqual(result['native']['skill_discovery']['sha256'],
                                 direct.sha(skill.read_bytes()) if skill else None)
                self.assertNotIn('SECRET', canonical(result))

    def test_failed_actual_tool_preserves_final_and_native_recovery(self):
        for mode, successful in (('tool-failed', 0), ('tool-recover', 1)):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                binary = self.setup_binary(directory, mode)
                declaration = dict(enabled=True, command='python3', args=['private-fixture'], enabled_tools=list(direct.TOOLS))
                server = direct.DirectServer(str(binary), direct.MODELS[0], directory, declaration, timeout=2)
                result = direct.episode(self.case(), 'plugin', server, None, 4)
                self.assertEqual(result['failure']['kind'], 'tool_failure', result)
                self.assertEqual(result['transcript'][-1]['role'], 'assistant')
                self.assertIn('Which format?', result['transcript'][-1]['content'])
                turn = result['native']['turns'][0]
                self.assertEqual(turn['status'], 'completed')
                self.assertEqual(turn['failed_mcp_calls'], 1)
                self.assertEqual(turn['successful_mcp_calls'], successful)
                self.assertEqual(len(turn['visible']), 1)
                self.assertEqual(sum(r['method'] == 'turn/start' for r in self.requests(directory)), 1)
                self.assertNotIn('SECRET', canonical(result))

    def test_startup_uses_exact_name_and_safe_status(self):
        for mode in ('startup-alias', 'startup-failed'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                binary = self.setup_binary(directory, mode)
                declaration = dict(enabled=True, command='python3', args=['fixture'])
                server = direct.DirectServer(str(binary), direct.MODELS[0], directory, declaration, timeout=2)
                result = direct.episode(self.case(), 'plugin', server, None, 4)
                self.assertEqual(result['failure']['kind'], 'route_refusal')
                self.assertFalse(any(r['method'] == 'turn/start' for r in self.requests(directory)))

    def test_instruction_sources_are_hashed_and_must_match(self):
        with tempfile.TemporaryDirectory() as directory:
            binary = self.setup_binary(directory)
            server = direct.DirectServer(str(binary), direct.MODELS[0], directory, timeout=2)
            result = direct.episode(self.case(), 'skill', server, None, 4, dict(count=2, sha256='different'))
            self.assertEqual(result['status'], 'error')
            self.assertFalse(any(r['method'] == 'turn/start' for r in self.requests(directory)))
            self.assertNotIn('SECRET', canonical(result))

    def test_all_model_routes_and_optional_fields(self):
        models = ('gpt-6.1-sol', 'gpt-6.2-sol', 'gpt-6.1-terra', 'gpt-6-luna',
                  'gpt-6.2-astra', 'gpt-6-astra', 'gpt-6-sol', 'gpt-5.6-luna')
        self.assertEqual(direct.MODELS, models)
        for model in models:
            with self.subTest(model=model), tempfile.TemporaryDirectory() as directory:
                binary = self.setup_binary(directory)
                server = direct.DirectServer(str(binary), model, directory, timeout=6)
                result = direct.episode(self.case(), 'baseline', server, None, 4)
                self.assertEqual(result['status'], 'ok', result)
                self.assertEqual(server.evidence['identity']['model'], model)
                for field in ('model', 'modelProvider', 'provider', 'serviceTier', 'serviceTierForTurn', 'effort'):
                    with self.assertRaises(NativeError): server.routing({'turn':{field:'other'}})

    def test_flush_failure_stops_entire_run(self):
        # Reuse full archive/run fixture while injecting one refusal, with no later admission.
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            binary = self.setup_binary(directory, 'reroute')
            case = self.case()
            (root / 'cases').write_text(canonical(case) + '\n')
            spec = importlib.util.spec_from_file_location('direct_failure_builder', direct.ROOT / 'packaging/build.py')
            builder = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(builder)
            manifest = builder.build(root / 'archives')
            args = argparse.Namespace(codex_bin=str(binary), model=direct.MODELS[0], effort='medium',
                service_tier='default', cases=str(root/'cases'), split=case['split'], output=str(root/'out'),
                skill_archive=root/'archives/intent-sift-skill.zip', skill_sha256=manifest['archives']['intent-sift-skill.zip']['sha256'],
                package_archive=root/'archives/intent-sift-plugin.zip', package_sha256=manifest['archives']['intent-sift-plugin.zip']['sha256'],
                arms=list(direct.ARMS), max_turns=4, timeout=2, response_bytes=65536)
            self.assertEqual(direct.run(args), 1)
            rows = Path(args.output).read_text().splitlines()
            self.assertEqual(len(rows), 1)
            self.assertEqual(json.loads(rows[0])['failure']['kind'], 'route_refusal')
            self.assertEqual(sum(r['method'] == 'thread/start' for r in self.requests(directory)), 1)

    def test_soft_failures_flush_and_continue_planned_comparisons(self):
        for mode in ('malformed', 'oversize', 'tool-failed'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                binary = self.setup_binary(directory, mode)
                spec = importlib.util.spec_from_file_location('direct_soft_builder', direct.ROOT / 'packaging/build.py')
                builder = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(builder)
                manifest = builder.build(root / 'archives')
                cases = [self.case(), self.case()]
                cases[1]['case_id'] += '-second'
                (root / 'cases').write_text(''.join(canonical(c) + '\n' for c in cases))
                args = argparse.Namespace(codex_bin=str(binary), model=direct.MODELS[0], effort='medium',
                    service_tier='default', cases=str(root/'cases'), split=cases[0]['split'], output=str(root/'out'),
                    skill_archive=root/'archives/intent-sift-skill.zip', skill_sha256=manifest['archives']['intent-sift-skill.zip']['sha256'],
                    package_archive=root/'archives/intent-sift-plugin.zip', package_sha256=manifest['archives']['intent-sift-plugin.zip']['sha256'],
                    arms=list(direct.ARMS), max_turns=4, timeout=2, response_bytes=256)
                self.assertEqual(direct.run(args), 1)
                rows = [json.loads(line) for line in Path(args.output).read_text().splitlines()]
                self.assertEqual(len(rows), 6)
                self.assertEqual([r['arm'] for r in rows], list(direct.ARMS) * 2)
                self.assertEqual(len({r['episode_id'] for r in rows}), 6)
                if mode == 'tool-failed':
                    self.assertEqual([r['status'] for r in rows], ['ok', 'ok', 'error'] * 2)
                    for row in rows[2::3]:
                        self.assertEqual(row['actual_native_mcp_calls'], 1)
                        self.assertEqual(row['successful_native_mcp_calls'], 0)
                        self.assertEqual(row['failed_native_mcp_calls'], 1)
                        self.assertIn('Which format?', row['transcript'][-1]['content'])
                else:
                    kind = 'response_limit' if mode == 'oversize' else 'candidate_failure'
                    self.assertTrue(all(r['failure']['kind'] == kind for r in rows))
                    self.assertTrue(all(r['native']['turns'][0]['visible'] for r in rows))
                self.assertEqual(Path(args.output).stat().st_mode & 0o777, 0o600)
                self.assertNotIn('SECRET', Path(args.output).read_text())
                self.assertNotIn(directory, Path(args.output).read_text())


class VisibleReplyTests(unittest.TestCase):
    def case(self):
        case = fixture()
        case['private']['answers'] = [dict(question='Which format?', answer='CSV'),
                                      dict(question='Use amount twenty-five?', answer='Yes')]
        case['later_messages'] = []
        return case

    def test_grounding_markup_unicode_sentences_and_internal_punctuation(self):
        for message, question, expected in [
                ('**WHICH   FORMAT?**', 'which format', 'normalized'),
                ('Work done. WHICH FORMAT?', 'which format', 'normalized'),
                ('“Cafe\u0301 format?”', 'CAFÉ FORMAT', 'normalized'),
                ('Which format?', 'Which format?', 'exact'),
                ('Use amount twenty five?', 'Use amount twenty-five?', 'unmatched'),
                ('Use `amount_total`?', 'Use `amount-total`?', 'unmatched'),
                ('Use +25?', 'Use -25?', 'unmatched'),
                ('Use 2.5?', 'Use 25?', 'unmatched'),
                ('WHICH FORMAT?\nwhich format!', 'Which format', 'ambiguous'),
                ('I cannot determine the format.', 'Which format?', 'unmatched')]:
            with self.subTest(message=message, question=question):
                self.assertEqual(direct.ground_question(message, question)[0], expected)
        case = self.case()
        messages, receipts = direct.visible_continuation(
            case, 1, 'Use amount twenty five?', ['Use amount twenty five?'], set())
        self.assertEqual(messages, [])
        self.assertEqual(receipts[0]['grounding'], 'exact')
        self.assertIsNone(receipts[0]['matched_index'])

    def aliases(self, root, entries, case=None):
        path = root / 'aliases.json'
        path.write_text(canonical(dict(aliases=entries)), encoding='utf-8')
        return path, direct.load_aliases(path, 'visible-normalized', [case or self.case()])

    def entry(self, phrases, index=0):
        return dict(case_id=self.case()['case_id'], answer_index=index, phrases=phrases)

    def test_alias_choice_no_alias_and_shared_index_one_use(self):
        case = self.case()
        self.assertEqual(direct.load_aliases(None, 'visible-normalized', [case]), (None, None))
        messages, receipts = direct.visible_continuation(case, 1, 'Output type?', ['Output type?'], set())
        self.assertEqual(messages, [])
        with tempfile.TemporaryDirectory() as directory:
            path, (aliases, hashed) = self.aliases(Path(directory), [
                self.entry(['Output type?', 'Output type?']), self.entry(['File format?'])])
            self.assertEqual(hashed, direct.sha(path.read_bytes()))
            mapping, used = aliases[case['case_id']], set()
            messages, receipts = direct.visible_continuation(case, 1,
                'Output type?\nFile format?\nWhich format?',
                ['Output type?', 'File format?', 'Which format?'], used, mapping)
            self.assertEqual([m['content'] for m in messages], ['CSV'])
            self.assertEqual([r['matched_index'] for r in receipts], [0, 0, 0])
            self.assertEqual([r['answer_choice'] for r in receipts], ['alias', 'alias', 'fixed'])
            self.assertEqual([r['delivered_origin'] for r in receipts], ['alias-source-reply', None, None])
            self.assertEqual(direct.visible_continuation(case, 2, 'Output type?',
                ['Output type?'], used, mapping)[0], [])
            # Private aliases never make undisplayed metadata eligible.
            self.assertEqual(direct.visible_continuation(case, 1, 'Finished.',
                ['Output type?'], set(), mapping)[0], [])

    def test_alias_validation_and_bounds(self):
        invalid = [[], [self.entry(['Which format?'], 1)],
                   [self.entry(['Output type?']), self.entry(['OUTPUT TYPE'], 1)],
                   [self.entry(['x'], True)], [self.entry(['x'], -1)], [self.entry(['x'], 2)],
                   [self.entry(['?'])], [self.entry(['é' * 1025])], [self.entry(['x'] * 17)],
                   [self.entry('x')], [self.entry([None])],
                   [dict(self.entry(['x']), case_id='outside-split')],
                   [dict(self.entry(['x']), answer='new fact')]]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for entries in invalid:
                with self.subTest(entries=entries), self.assertRaises(ValueError):
                    self.aliases(root, entries)
            path, _ = self.aliases(root, [self.entry(['é' * 1024])])
            with self.assertRaises(ValueError):
                direct.load_aliases(path, 'exact', [self.case()])
            for raw in (b' ' * (direct.ALIAS_BYTES + 1), b'\xff',
                        b'{"aliases": [], "aliases": []}', b'{"aliases": [], "extra": 1}'):
                path.write_bytes(raw)
                with self.assertRaises(ValueError):
                    direct.load_aliases(path, 'visible-normalized', [self.case()])

    def test_ambiguous_fixed_bank_refuses_without_alias(self):
        case = self.case()
        case['private']['answers'].append(dict(question='WHICH FORMAT!', answer='Conflicting'))
        messages, receipts = direct.visible_continuation(case, 1, 'Which format?', ['Which format?'], set())
        self.assertEqual(messages, [])
        self.assertIsNone(receipts[0]['answer_choice'])
        with tempfile.TemporaryDirectory() as directory, self.assertRaises(ValueError):
            self.aliases(Path(directory), [self.entry(['which format'])], case)

    def test_unseen_metadata_preserves_work_and_original_scheduled_correction(self):
        class Fake:
            def __init__(self): self.evidence, self.inputs = {}, []
            def begin(self, skill): return dict(count=1, sha256='source')
            def turn(self, incoming, turn):
                self.inputs.append(copy.deepcopy(incoming))
                return canonical(dict(message='Authored draft.', questions=['Which format?']))
            def close(self): pass
        case = self.case()
        case['later_messages'] = [dict(after_turn=3, content='Scheduled correction')]
        exact = direct.episode(case, 'baseline', Fake(), None, 4)
        self.assertEqual(exact['failure']['kind'], 'candidate_failure')
        server = Fake()
        result = direct.episode(case, 'baseline', server, None, 4, reply_mode='visible-normalized')
        self.assertEqual(result['status'], 'ok')
        self.assertEqual(server.inputs[1:3], [[], []])
        self.assertEqual(server.inputs[3][0]['content'], 'Scheduled correction')
        self.assertEqual(len([m for m in result['transcript'] if m['role'] == 'assistant']), 4)
        self.assertTrue(all(r['matches'][0]['undisplayed_metadata'] for r in result['replies']))
        # Envelope type/count checks are still strict.
        for questions in ([None], [''], ['Which format?'] * 13, 'Which format?'):
            with patch.object(Fake, 'turn', return_value=canonical(dict(message='Draft', questions=questions))):
                result = direct.episode(case, 'baseline', Fake(), None, 4, reply_mode='visible-normalized')
                self.assertEqual(result['failure']['kind'], 'candidate_failure')

    def test_oversized_exact_multibyte_question_keeps_work_and_scheduled_correction(self):
        bounded = 'é' * (direct.PHRASE_BYTES // 2)
        question = bounded + '?'
        self.assertLess(len(question), direct.PHRASE_BYTES)
        self.assertGreater(len(question.encode('utf-8')), direct.PHRASE_BYTES)
        self.assertEqual(direct.ground_question(bounded, bounded), ('exact', [0, len(bounded)]))
        self.assertEqual(direct.ground_question(question, question), ('unmatched', None))
        self.assertEqual(direct.ground_question(question.upper(), question), ('unmatched', None))

        class Fake:
            def __init__(self): self.evidence, self.inputs = {}, []
            def begin(self, skill): return dict(count=1, sha256='source')
            def turn(self, incoming, turn):
                self.inputs.append(copy.deepcopy(incoming))
                return canonical(dict(message=question, questions=[question]))
            def close(self): pass

        case = self.case()
        case['private']['answers'] = [dict(question=question, answer='CSV')]
        case['later_messages'] = [dict(after_turn=3, content='Scheduled correction')]
        server = Fake()
        result = direct.episode(case, 'baseline', server, None, 4, reply_mode='visible-normalized')
        self.assertEqual(result['status'], 'ok')
        self.assertEqual(server.inputs[1:3], [[], []])
        self.assertEqual([m['content'] for m in server.inputs[3]], ['Scheduled correction'])
        self.assertEqual([json.loads(m['content'])['message'] for m in result['transcript']
                          if m['role'] == 'assistant'],
                         [question] * 4)
        self.assertEqual([m['content'] for m in result['transcript'] if m.get('source') == 'scheduled'],
                         ['Scheduled correction'])
        self.assertFalse(any(m.get('source') == 'fixed-source-reply' for m in result['transcript']))
        for receipt in result['replies']:
            self.assertEqual(receipt['matches'], [dict(grounding='unmatched', visible_span=None,
                undisplayed_metadata=True, matched_index=None, answer_choice=None, delivered_origin=None)])

        # Historical exact mode continues to deliver this fixed answer.
        server = Fake()
        exact = direct.episode(case, 'baseline', server, None, 4)
        self.assertEqual(exact['status'], 'ok')
        self.assertEqual(server.inputs[1][0]['content'], 'CSV')

    def test_run_binds_mode_exact_alias_bytes_and_validates_before_admission(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            binary = root / 'binary'
            binary.write_bytes(b'offline-only')
            case = self.case()
            path, _ = self.aliases(root, [self.entry(['Output type?'])])
            args = argparse.Namespace(cases='unused', split=case['split'], codex_bin=str(binary),
                model=direct.MODELS[0], effort='medium', service_tier='default', arms=['baseline'],
                skill_archive='unused', skill_sha256='unused', package_archive='unused',
                package_sha256='unused', max_turns=4, timeout=2, response_bytes=65536,
                reply_mode='visible-normalized', reply_aliases=str(path))
            with patch.object(direct, 'load_prepared', return_value=[case]), \
                    patch.object(direct, 'unpack', return_value={}), patch.object(direct, 'Package'), \
                    patch.object(direct, 'DirectServer') as server, \
                    patch.object(direct, 'episode', return_value=dict(status='ok')) as episode:
                server.return_value.evidence = dict(tools=[])
                materials = []
                for i, mode in enumerate(('visible-normalized', 'visible-normalized', 'exact')):
                    if i == 1:
                        path.write_bytes(path.read_bytes() + b'\n')
                    args.reply_mode = mode
                    args.reply_aliases = str(path) if mode == 'visible-normalized' else None
                    args.output = str(root / str(i))
                    self.assertEqual(direct.run(args), 0)
                    row = json.loads(Path(args.output).read_text())
                    material = row['signature_material']
                    self.assertEqual(row['run_signature'], digest(material))
                    self.assertEqual(material['reply_protocol']['mode'], mode)
                    self.assertEqual(material['reply_protocol']['alias_sha256'],
                                     direct.sha(path.read_bytes()) if args.reply_aliases else None)
                    self.assertNotIn('Output type', canonical(row))
                    self.assertNotIn(directory, canonical(row))
                    materials.append(material['reply_protocol'])
                self.assertNotEqual(materials[0], materials[1])
                self.assertNotEqual(materials[1], materials[2])
                self.assertEqual(episode.call_args.args[-2:], ('exact', None))
                server.reset_mock()
                args.reply_aliases = str(path)
                args.output = str(root / 'invalid')
                with self.assertRaises(ValueError): direct.run(args)
                server.assert_not_called()
                self.assertFalse(Path(args.output).exists())


if __name__ == '__main__':
    unittest.main()
