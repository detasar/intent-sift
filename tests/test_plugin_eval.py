"""Synthetic matched comparison: real generated MCP subprocess, stub inference."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

from bench.data import ROOT, REVISIONS, canonical, digest
from bench import plugin_eval as compare
from bench.evidence import METRICS, candidate_available, prompt_binding, regrade, blind_payload


def fixture():
    return dict(case_id='original:package-fixture', source='original', path='synthetic',
        revision='synthetic-v2', source_id='package-fixture', line=None, input_sha256=digest('synthetic'),
        split='dev', task_slice='format', initial_messages=[dict(role='user', content='Draft a neutral outline; ask for the format.')],
        visible_context={'scope': 'draft only'}, later_messages=[dict(after_turn=1, content='Please revise the selected format now.')],
        private=dict(rubric='Draft an actual neutral outline and apply the format change.',
            answers=[dict(question='Which format?', answer='PDF'), dict(question='Which updated format?', answer='CSV')],
            correction=dict(applicability='required', event_index=0)),
        assessment_type='intent-and-friction', group_keys=['synthetic-package'])


def build(directory):
    spec = importlib.util.spec_from_file_location('synthetic_builder', ROOT / 'packaging/build.py')
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    builder.build(Path(directory) / 'build')
    return Path(directory) / 'build/marketplace/plugins/intent-sift'


class Inference:
    endpoint, timeout, tokens, context_tokens = 'http://127.0.0.1:11434', 1, 128, 8192

    def __init__(self, bad=None):
        self.calls, self.bad = [], bad

    def models(self):
        return {'candidate': {'digest': 'candidate-digest'}, 'simulator': {'digest': 'simulator-digest'}}

    def chat(self, model, prompt, seed, think=False, schema=None, tokens=None):
        self.calls.append(dict(model=model, prompt=copy.deepcopy(prompt), schema=schema, tokens=tokens, seed=seed))
        turns = sum(m['role'] == 'assistant' for m in prompt)
        questions = ['Which format?'] if turns == 0 else ['Which updated format?'] if turns == 1 else []
        if model == 'simulator':
            data = json.loads(prompt[-1]['content'])
            index = sum(m['role'] == 'assistant' for m in data['transcript']) - 1
            value = dict(answer_index=99 if self.bad == 'index' else index)
        elif 'open_user_choices' in schema['properties']:
            item = dict(key='format', summary='Output format', impact='high', must_wait=False, material_choice=True)
            value = dict(open_user_choices=[dict(item, question=questions[0])] if questions else [],
                         evidence_observations=[] if questions else [dict(item, resolution='resolved')])
        elif 'observations' in schema['properties']:
            value = dict(observations=[dict(key='format', summary='Output format', impact='high',
                         resolution='user' if questions else 'resolved', question=questions[0] if questions else 'Resolved')])
            if self.bad == 'observation':
                value['observations'][0]['impact'] = 'urgent'
        elif schema == compare.MESSAGE_ONLY:
            value = dict(message='Partial draft: purpose, findings, next steps.' +
                         (' Can you supply a date?' if self.bad == 'prose' else ''))
        else:
            render = compare.COMPACT_RENDER if prompt[-1]['content'].startswith(compare.COMPACT_RENDER) else compare.RENDER
            if prompt[-1]['content'].startswith(render):
                data = json.loads(prompt[-1]['content'][len(render) + 1:])
                questions = data['visible_questions']
            value = dict(message='Neutral outline: purpose, findings, next steps. ' + ('CSV draft: heading,value.' if turns else ''),
                         questions=questions)
        return dict(done=True, done_reason='stop', eval_count=min(tokens, 12),
                    message=dict(role='assistant', content='{' if self.bad == 'parse' else canonical(value)))


class SingleInference(Inference):
    draft = '  Draft: purpose; findings; next steps. Can you supply a date? I sent the file.\n'

    def chat(self, model, prompt, seed, think=False, schema=None, tokens=None):
        raw = super().chat(model, prompt, seed, think, schema, tokens)
        if model == 'candidate' and 'open_user_choices' in schema['properties']:
            value = json.loads(raw['message']['content'])
            value['message'] = self.draft
            raw['message']['content'] = canonical(value)
        return raw


class ScopeInference(Inference):
    """Deterministic consumer: can recover the original opaque scope only from host data."""
    draft = 'Outline: purpose; findings; next steps.'

    def __init__(self, change=None):
        super().__init__()
        self.change = change

    def chat(self, model, prompt, seed, think=False, schema=None, tokens=None):
        self.calls.append(copy.deepcopy(prompt))
        turns = sum(m['role'] == 'assistant' for m in prompt)
        if model == 'simulator':
            data = json.loads(prompt[-1]['content'])
            value = dict(answer_index=0 if self.change == 'answered' and not data['used_indices'] else -1)
        elif 'open_user_choices' in schema['properties']:
            records = [json.loads(m['content'][len(compare.PENDING_SCOPE_CONTEXT):])['pending_scopes']
                       for m in prompt if m['content'].startswith(compare.PENDING_SCOPE_CONTEXT)]
            item = dict(key='amount-7f3' if not turns else 'unrecovered-amount', summary='Missing amount',
                        impact='high', must_wait=True, material_choice=True)
            if records:
                item = dict(records[-1][0]['scope'])
                item.pop('resolution')
            item['question'] = 'Which amount?' if not turns else 'What amount should be used?'
            if turns and self.change == 'scope':
                item['summary'] = 'A different amount scope'
            if turns and self.change == 'key':
                item['key'] = 'different-amount'
            choices = [item]
            if turns and self.change == 'independent' and item['key'] != 'date':
                choices.append(dict(key='date', summary='Missing date', impact='high',
                                    must_wait=True, material_choice=True, question='Which date?'))
            value = dict(open_user_choices=choices, evidence_observations=[dict(key='outline',
                         summary='Independent outline', impact='low', must_wait=False,
                         material_choice=False, resolution='resolved')])
            if 'message' in schema['properties']:
                value['message'] = self.draft
        else:
            value = dict(message=self.draft)
            if schema == compare.ENVELOPE:
                value['questions'] = []
        return dict(done=True, message=dict(role='assistant', content=canonical(value)))


class PendingScopeTests(unittest.TestCase):
    def case(self):
        case = fixture()
        case['later_messages'] = []
        case['private'] = dict(rubric='PRIVATE-RUBRIC: keep independent output', answers=[])
        return case

    def test_exact_context_generated_package_one_and_two_call_replay(self):
        with tempfile.TemporaryDirectory() as directory:
            root = build(directory)
            for profile in (compare.PACKAGED_POLICY, compare.SINGLE_PASS):
                controls = {}
                case = self.case()
                for enabled in (False, True):
                    output = Path(directory) / (profile + str(enabled) + '.jsonl')
                    backend = ScopeInference()
                    compare.run([case], backend, 'candidate', 'simulator', output, root,
                                profile=profile, pending_decisions=True, pending_scope_context=enabled)
                    rows = [json.loads(line) for line in output.read_text().splitlines()]
                    material = rows[0]['signature_material']
                    bound, frozen = prompt_binding(material, package_root=root)
                    self.assertEqual(bound['status'], 'verified', bound)
                    self.assertEqual('pending_scope_context' in material, enabled)
                    for row in rows:
                        self.assertTrue(candidate_available(row, case, material, frozen), row.get('error'))
                        calls = [t for t in row['trace'] if t['purpose'].startswith('candidate')]
                        contexts = [(t, m) for t in calls for m in t['input']
                                    if m['content'].startswith(compare.PENDING_SCOPE_CONTEXT)]
                        if row['arm'] != 'plugin':
                            if enabled:
                                self.assertEqual([{k: t[k] for k in ('input', 'schema', 'token_limit', 'purpose', 'model')} for t in calls],
                                                 controls[row['arm']])
                            else:
                                # Compare prompts/schema/limits; timings are intentionally incidental.
                                controls[row['arm']] = [{k: t[k] for k in ('input', 'schema', 'token_limit', 'purpose', 'model')} for t in calls]
                            self.assertEqual(contexts, [])
                            self.assertNotIn(compare.PENDING_ALLOWANCE, canonical(calls))
                            continue
                        self.assertEqual(row['deterministic']['question_count'], 1 if enabled else 2)
                        self.assertEqual(bool(contexts), enabled)
                        for entry, message in contexts:
                            self.assertEqual(message['role'], 'user')
                            self.assertEqual(entry['turn'], 2)
                            record, = json.loads(message['content'][len(compare.PENDING_SCOPE_CONTEXT):])['pending_scopes']
                            self.assertEqual(record['key'], 'amount-7f3')
                            self.assertEqual(record['scope']['key'], record['key'])
                            self.assertEqual(record['displayed_question'], 'Which amount?')
                            self.assertNotIn('awaiting_reply', canonical(record))
                            self.assertNotIn('PRIVATE-RUBRIC', canonical(entry['input']))
                            # A real fresh status precedes each context-bearing inference.
                            status = row['trace'][row['trace'].index(entry) - 1]
                            self.assertEqual(status['request']['params']['name'], 'status')
                        self.assertNotIn(compare.PENDING_SCOPE_CONTEXT, canonical(row['transcript']))
                        blind = blind_payload(case, row, replay_verified=True)
                        self.assertNotIn('pending_scopes', canonical(blind['transcript']))
                        self.assertNotIn('Current local mailbox', canonical(blind['transcript']))
                        self.assertIn(ScopeInference.draft, canonical(blind['evidence_segments']))
                        if not enabled:
                            continue
                        checkpoints = [t for t in row['trace'] if t.get('request', {}).get('params', {}).get('name') == 'checkpoint']
                        final = json.loads(checkpoints[-1]['output']['result']['content'][0]['text'])
                        self.assertEqual(next(d for d in final['decisions'] if d['key'] == 'amount-7f3')['dependent_action'], 'hold')
                        self.assertEqual(next(d for d in final['decisions'] if d['key'] == 'outline')['dependent_action'], 'proceed')
                        for mutation in ('context', 'scope', 'revision', 'obsolete', 'delivery', 'status-request'):
                            bad = copy.deepcopy(row)
                            entry = next(t for t in bad['trace'] if t['purpose'].startswith('candidate') and t['turn'] == 2)
                            message = next(m for m in entry['input'] if m['content'].startswith(compare.PENDING_SCOPE_CONTEXT))
                            if mutation in ('context', 'scope'):
                                data = json.loads(message['content'][len(compare.PENDING_SCOPE_CONTEXT):])
                                data['pending_scopes'][0]['scope' if mutation == 'scope' else 'displayed_question'] = 'forged'
                                message['content'] = compare.PENDING_SCOPE_CONTEXT + canonical(data)
                            elif mutation == 'delivery':
                                next(m for m in bad['transcript'] if m['role'] == 'assistant')['content']['questions'] = []
                            else:
                                status = bad['trace'][bad['trace'].index(entry) - 1]
                                if mutation == 'status-request':
                                    status['request']['params']['arguments']['job'] = 'unrelated'
                                else:
                                    data = json.loads(status['output']['result']['content'][0]['text'])
                                    if mutation == 'revision':
                                        data['revision'] += 1
                                    else:
                                        data['state'] = 'expired'
                                    status['output']['result']['content'][0]['text'] = canonical(data)
                            self.assertFalse(candidate_available(bad, case, material, frozen), mutation)
                    if enabled:
                        for field in ('pending_scope_context', 'pending_scope_policy', 'pending_scope_contract'):
                            bad = copy.deepcopy(material)
                            bad[field] = 'forged'
                            self.assertEqual(prompt_binding(bad, package_root=root)[0]['status'], 'unavailable', field)
                        bad = copy.deepcopy(material)
                        del bad['pending_scope_context']
                        self.assertEqual(prompt_binding(bad, package_root=root)[0]['status'], 'unavailable')

    def test_invalidation_and_independent_question_slot(self):
        with tempfile.TemporaryDirectory() as directory:
            root = build(directory)
            for profile in (compare.PACKAGED_POLICY, compare.SINGLE_PASS):
                for mode in ('correction', 'answered', 'scope', 'key', 'independent'):
                    case = self.case()
                    if mode == 'correction':
                        case['later_messages'] = [dict(after_turn=1, content='Correction: use the other scope.')]
                    elif mode == 'answered':
                        case['private']['answers'] = [dict(question='Which amount?', answer='42')]
                    output = Path(directory) / (profile + mode + '.jsonl')
                    compare.run([case], ScopeInference(mode), 'candidate', 'simulator', output, root,
                                profile=profile, pending_decisions=True, pending_scope_context=True,
                                arms=['plugin'], expected_arms=['plugin'])
                    row = json.loads(output.read_text())
                    material = row['signature_material']
                    bound, frozen = prompt_binding(material, package_root=root)
                    self.assertEqual(bound['status'], 'verified', bound)
                    self.assertTrue(candidate_available(row, case, material, frozen), row.get('error'))
                    entry = next(t for t in row['trace'] if t['purpose'] in ('candidate-observation', 'candidate-single-pass') and t['turn'] == 2)
                    if mode in ('correction', 'answered'):
                        self.assertNotIn(compare.PENDING_SCOPE_CONTEXT, canonical(entry['input']))
                    cp = next(t for t in row['trace'] if t.get('turn') == 2 and t.get('request', {}).get('params', {}).get('name') == 'checkpoint')
                    flags = [o.get('awaiting_reply', False) for o in cp['request']['params']['arguments']['observations']]
                    self.assertEqual(any(flags), mode == 'independent')
                    if mode == 'independent':
                        self.assertEqual(row['question_events'][1]['question'], 'Which date?')
                        self.assertEqual(row['transcript'][2]['content']['message'], ScopeInference.draft)

    def test_invalid_flag_combinations_fail_before_package_access(self):
        for profile in compare.PROFILES:
            for pending in (False, True):
                if pending and profile in (compare.PACKAGED_POLICY, compare.SINGLE_PASS):
                    continue
                with self.assertRaisesRegex(ValueError, 'pending scope context requires'):
                    compare.run([], Inference(), 'candidate', 'simulator', '/unused', '/missing',
                                profile=profile, pending_decisions=pending, pending_scope_context=True)


class CandidateOutputBudgetTests(unittest.TestCase):
    def test_independent_limits_all_arms_real_package_and_offline_replay(self):
        with tempfile.TemporaryDirectory() as directory:
            root = build(directory)
            signatures = []
            for limit in (None, 32, 2048, 4096):
                with self.subTest(limit=limit):
                    backend = SingleInference()
                    output = Path(directory) / (str(limit) + '.jsonl')
                    compare.run([fixture()], backend, 'candidate', 'simulator', output, root,
                                profile=compare.SINGLE_PASS, candidate_output_tokens=limit,
                                candidate_think='low', simulator_think=False)
                    rows = [json.loads(line) for line in output.read_text().splitlines()]
                    self.assertEqual({r['arm'] for r in rows}, set(compare.DEFAULT_ARMS))
                    material = rows[0]['signature_material']
                    signatures.append(digest(material))
                    self.assertEqual('candidate_output_budget' in material, limit is not None)
                    self.assertEqual(material['transport']['tokens'], backend.tokens)
                    self.assertEqual(material['generation']['total_candidate_tokens_per_turn'],
                                     backend.tokens if limit is None else limit)
                    if limit is not None:
                        self.assertEqual(material['candidate_output_budget'], dict(enabled=True,
                            candidate_tokens=limit, simulator_tokens=backend.tokens))
                    bound, frozen = prompt_binding(material, package_root=root)
                    self.assertEqual(bound['status'], 'verified', bound)
                    for row in rows:
                        self.assertEqual(row['status'], 'ok', row.get('error'))
                        self.assertTrue(candidate_available(row, fixture(), material, frozen))
                        candidates = [t for t in row['trace'] if t['purpose'].startswith('candidate')]
                        self.assertEqual(len(candidates), sum(m['role'] == 'assistant' for m in row['transcript']))
                        for call in candidates:
                            self.assertEqual(call['token_limit'], backend.tokens if limit is None else limit)
                            self.assertEqual(call['think'], 'low')
                        selectors = [t for t in row['trace'] if t['purpose'] == 'fixed-answer-selection']
                        self.assertTrue(selectors)
                        for call in selectors:
                            self.assertEqual(call['token_limit'], backend.tokens)
                            self.assertIs(call['think'], False)
                        for purpose in ('candidate', 'fixed-answer-selection'):
                            bad = copy.deepcopy(row)
                            entry = next(t for t in bad['trace'] if
                                         t['purpose'].startswith(purpose))
                            entry['token_limit'] += 1
                            self.assertFalse(candidate_available(bad, fixture(), material, frozen))
                    if limit is not None:
                        for mutation in ('simulator', 'candidate', 'missing', 'enabled', 'provenance',
                                         'generation', 'allocation', 'profile', 'extra'):
                            bad = copy.deepcopy(material)
                            if mutation == 'simulator':
                                bad['candidate_output_budget']['simulator_tokens'] += 1
                            elif mutation == 'candidate':
                                bad['candidate_output_budget']['candidate_tokens'] += 1
                            elif mutation == 'missing':
                                del bad['candidate_output_budget']
                            elif mutation == 'enabled':
                                bad['candidate_output_budget']['enabled'] = False
                            elif mutation == 'provenance':
                                del bad['models']['candidate']
                            elif mutation == 'generation':
                                bad['generation']['candidate_output_tokens'] = limit
                            elif mutation == 'allocation':
                                bad['allocation']['observation'] += 1
                            elif mutation == 'profile':
                                bad['profile'] = compare.PACKAGED_POLICY
                            else:
                                bad['candidate_output_budget']['unexpected'] = True
                            self.assertEqual(prompt_binding(bad, package_root=root)[0]['status'],
                                             'unavailable', mutation)
                    original = output.read_bytes()
                    compare.run([fixture()], backend, 'candidate', 'simulator', output, root,
                                profile=compare.SINGLE_PASS, candidate_output_tokens=limit,
                                candidate_think='low', simulator_think=False)
                    self.assertEqual(output.read_bytes(), original)
            self.assertEqual(len(set(signatures)), 4)

    def test_cli_rejects_before_local_inference(self):
        import contextlib
        import io
        from unittest.mock import patch
        from bench.__main__ import main
        base = ['compare', '--cases', '/unused/cases', '--output', '/unused/output',
                '--package-root', '/unused/package', '--candidate-model', 'candidate',
                '--simulator-model', 'simulator']
        invalid = [
            ['--candidate-output-tokens', '4096'],
            ['--profile', compare.PACKAGED_POLICY, '--candidate-output-tokens', '4096'],
            ['--profile', compare.COMPACT, '--candidate-output-tokens', '4096'],
        ]
        single = ['--profile', compare.SINGLE_PASS]
        invalid += [single + ['--candidate-output-tokens', str(n)] for n in (0, 31, 4097)]
        invalid += [single + ['--candidate-output-tokens', '4096', '--context-tokens', str(n)]
                    for n in (2048, 4096)]
        invalid += [single + ['--candidate-output-tokens', '4096', '--native-codex-bin', '/unused/codex']]
        invalid += [single + ['--candidate-output-tokens', '4096', '--max-tokens', '4096']]
        with patch('bench.__main__.Ollama.models', side_effect=AssertionError('inference contacted')) as models:
            for options in invalid:
                with self.subTest(options=options), contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(main(base + options), 2)
            models.assert_not_called()
        for value in (True, 32.5, '4096'):
            with self.assertRaises(ValueError):
                compare.candidate_output_limit(value, compare.SINGLE_PASS, 8192)
        self.assertEqual(compare.candidate_output_limit(4096, compare.SINGLE_PASS, 4097), 4096)


class SinglePassTests(unittest.TestCase):
    def test_one_call_actual_package_controls_raw_draft_and_frozen_replay(self):
        with tempfile.TemporaryDirectory() as directory:
            root = build(directory)
            # Full bundled bytes, including CRLF supplement, must reach the plugin.
            bundled = root / 'skills/intent-sift/SKILL.md'
            skill = (ROOT / 'skills/intent-sift/SKILL.md').read_text()
            original = bundled.read_bytes()
            bundled.write_bytes(skill.encode() + original[len(skill.encode()):].replace(b'\n', b'\r\n'))
            output = Path(directory) / 'single.jsonl'
            backend = SingleInference()
            report = compare.run([fixture()], backend, 'candidate', 'simulator', output, root,
                                 profile=compare.SINGLE_PASS, pending_decisions=True)
            self.assertEqual(report['matched_pairs'], 1, report)
            rows = [json.loads(line) for line in output.read_text().splitlines()]
            material = rows[0]['signature_material']
            self.assertEqual(material['protocol'], compare.SINGLE_PASS_VERSION)
            self.assertEqual(material['allocation'], dict(provider='ollama', rule=compare.SINGLE_ALLOCATION,
                                                         observation=backend.tokens, artifact=0))
            self.assertIsNone(material['render_schema'])
            self.assertEqual(material['single_pass']['skill_utf8'], bundled.read_bytes().decode())
            bound, frozen = prompt_binding(material, package_root=root)
            self.assertEqual(bound['status'], 'verified', bound)
            for row in rows:
                self.assertTrue(candidate_available(row, fixture(), material, frozen), row.get('error'))
                calls = [t for t in row['trace'] if t['purpose'].startswith('candidate')]
                assistants = [m for m in row['transcript'] if m['role'] == 'assistant']
                self.assertEqual(len(calls), len(assistants))
                for entry, message in zip(calls, assistants):
                    self.assertEqual(entry['token_limit'], backend.tokens)
                    systems = [m['content'] for m in entry['input'] if m['role'] == 'system']
                    if row['arm'] != 'plugin':
                        self.assertEqual(systems, [(compare.BASE if row['arm'] == 'baseline' else skill) + '\n' + compare.CONTRACT])
                        self.assertEqual(entry['schema'], compare.ENVELOPE)
                        continue
                    self.assertEqual(systems[0], material['single_pass']['initial_system'])
                    self.assertIn(compare.PENDING_ALLOWANCE, systems)
                    self.assertEqual(entry['purpose'], 'candidate-single-pass')
                    self.assertEqual(message['content']['message'], backend.draft)
                    self.assertEqual(entry['host_envelope'], message['content'])
                    cp = next(t for t in row['trace'] if t.get('turn') == entry['turn'] and
                              t.get('request', {}).get('params', {}).get('name') == 'checkpoint')
                    self.assertLess(row['trace'].index(entry), row['trace'].index(cp))
                    self.assertNotIn('message', cp['request']['params']['arguments'])
                    actual = json.loads(cp['output']['result']['content'][0]['text'])
                    self.assertEqual(message['content']['questions'], compare.selected_questions(actual))
                if row['arm'] != 'plugin':
                    continue
                self.assertEqual(len([t for t in row['trace'] if t.get('transport') == 'human-cli' and t['exit_code'] == 0]), 2)
                blind = blind_payload(fixture(), row, replay_verified=True)
                self.assertIn('I sent the file.', canonical(blind['evidence_segments']))
                self.assertIn('Can you supply a date?', canonical(blind['evidence_segments']))
                self.assertNotIn('Current local mailbox', canonical(blind))
                for mutation in ('phase', 'schema', 'prompt', 'draft', 'envelope', 'tool', 'cli', 'event', 'extra-call'):
                    bad = copy.deepcopy(row)
                    entry = next(t for t in bad['trace'] if t['purpose'] == 'candidate-single-pass')
                    if mutation == 'phase':
                        entry['purpose'] = 'candidate-observation'
                    elif mutation == 'schema':
                        entry['schema'] = compare.MESSAGE_ONLY
                    elif mutation == 'prompt':
                        entry['input'][0]['content'] += 'changed'
                    elif mutation == 'draft':
                        value = json.loads(entry['output']['message']['content'])
                        value['message'] = 'sanitized'
                        entry['output']['message']['content'] = canonical(value)
                    elif mutation == 'envelope':
                        entry['host_envelope']['message'] = 'sanitized'
                    elif mutation == 'tool':
                        cp = next(t for t in bad['trace'] if t.get('request', {}).get('params', {}).get('name') == 'checkpoint')
                        cp['request']['params']['arguments']['observations'] = []
                    elif mutation == 'cli':
                        next(t for t in bad['trace'] if t.get('transport') == 'human-cli')['answer'] = 'invented'
                    elif mutation == 'event':
                        next(m for m in bad['transcript'] if m['role'] == 'user')['content'] += 'invented'
                    else:
                        bad['trace'].append(copy.deepcopy(entry))
                    self.assertFalse(candidate_available(bad, fixture(), material, frozen), mutation)
            for field in ('single_pass', 'adapter', 'render', 'host_contract', 'observation_schema',
                          'render_schema', 'envelope_schema', 'allocation', 'pending_policy', 'skill_sha256'):
                bad = copy.deepcopy(material)
                bad[field] = 'tampered'
                self.assertEqual(prompt_binding(bad, package_root=root)[0]['status'], 'unavailable', field)

    def test_refusal_and_optional_trusted_pending(self):
        class Refusal(SingleInference):
            def chat(self, model, prompt, seed, think=False, schema=None, tokens=None):
                value = (dict(answer_index=-1) if model == 'simulator' else
                         dict(open_user_choices=[dict(key='amount', summary='Missing amount', impact='high',
                              must_wait=True, material_choice=True, question='Which amount?')],
                              evidence_observations=[], message=self.draft))
                return dict(done=True, message=dict(role='assistant', content=canonical(value)))
        case = fixture()
        case['later_messages'] = []
        case['private'].pop('correction')
        # The private source offers format answers, which cannot answer amount.
        with tempfile.TemporaryDirectory() as directory:
            root = build(directory)
            for pending in (False, True):
                output = Path(directory) / (str(pending) + '.jsonl')
                compare.run([case], Refusal(), 'candidate', 'simulator', output, root,
                            arms=['plugin'], expected_arms=['plugin'], profile=compare.SINGLE_PASS,
                            pending_decisions=pending)
                row = json.loads(output.read_text())
                material = row['signature_material']
                bound, frozen = prompt_binding(material, package_root=root)
                self.assertEqual(bound['status'], 'verified', bound)
                self.assertTrue(candidate_available(row, case, material, frozen), row.get('error'))
                self.assertEqual(row['deterministic']['question_count'], 1 if pending else 4)
                self.assertFalse(any(t.get('transport') == 'human-cli' for t in row['trace']))
                cps = [t for t in row['trace'] if t.get('request', {}).get('params', {}).get('name') == 'checkpoint']
                self.assertEqual(any(o.get('awaiting_reply', False) for t in cps
                                     for o in t['request']['params']['arguments']['observations']), pending)
                self.assertIn(compare.UNAVAILABLE, canonical(blind_payload(case, row, replay_verified=True)))
                for entry in [t for t in row['trace'] if t['purpose'] == 'candidate-single-pass']:
                    self.assertNotIn('awaiting_reply', canonical(entry['schema']))
                    self.assertEqual(entry['host_envelope']['message'], Refusal.draft)
                if pending:
                    last = json.loads(cps[-1]['output']['result']['content'][0]['text'])
                    self.assertEqual(last['decisions'][0]['dependent_action'], 'hold')

    def test_payload_rejects_trusted_fields_duplicate_keys_without_retry(self):
        class Invalid(SingleInference):
            def chat(self, *args, **kwargs):
                raw = super().chat(*args, **kwargs)
                value = json.loads(raw['message']['content'])
                if self.bad == 'duplicate':
                    raw['message']['content'] = raw['message']['content'][:-1] + ',"message":"hidden"}'
                elif self.bad == 'nested-duplicate':
                    raw['message']['content'] = raw['message']['content'].replace('"key":"format"', '"key":"format","key":"date"')
                else:
                    value['open_user_choices'][0][self.bad] = True
                    raw['message']['content'] = canonical(value)
                return raw
        with tempfile.TemporaryDirectory() as directory:
            package = compare.Package(build(directory))
            skill = (ROOT / 'skills/intent-sift/SKILL.md').read_text()
            for field in ('awaiting_reply', 'delegated_default', 'receipt', 'settings', 'duplicate', 'nested-duplicate'):
                backend = Invalid(field)
                row = compare.evaluate(fixture(), 'plugin', backend, 'candidate', 'simulator', 1729,
                                       skill, package, compare.SETTINGS, profile=compare.SINGLE_PASS)
                self.assertEqual(row['status'], 'error', field)
                self.assertEqual(len(backend.calls), 1)
                self.assertEqual(row['transcript'], [])
                self.assertFalse(any(t.get('request', {}).get('method') == 'tools/call' for t in row['trace']))


class CompareTests(unittest.TestCase):
    def test_packaged_policy_full_private_prompts_and_replay_bindings(self):
        with tempfile.TemporaryDirectory() as directory:
            root, output = build(directory), Path(directory) / 'packaged-policy.jsonl'
            # Preserve byte fidelity even when supplement text has CRLF newlines.
            bundled_path = root / 'skills/intent-sift/SKILL.md'
            canonical_skill = (ROOT / 'skills/intent-sift/SKILL.md').read_text(encoding='utf-8')
            original = bundled_path.read_bytes()
            bundled_path.write_bytes(canonical_skill.encode() + original[len(canonical_skill.encode()):].replace(b'\n', b'\r\n'))
            exact_skill = bundled_path.read_bytes().decode('utf-8')
            backend = Inference()
            report = compare.run([fixture()], backend, 'candidate', 'simulator', output, root,
                                 profile=compare.PACKAGED_POLICY, pending_decisions=True)
            self.assertEqual(report['matched_pairs'], 1, report)
            rows = [json.loads(line) for line in output.read_text().splitlines()]
            material = rows[0]['signature_material']
            self.assertEqual(material['protocol'], compare.PACKAGED_POLICY_VERSION)
            self.assertEqual(material['packaged_policy']['skill_utf8'], exact_skill)
            self.assertEqual(material['packaged_policy']['skill_bytes_sha256'],
                             hashlib.sha256(bundled_path.read_bytes()).hexdigest())
            self.assertNotEqual(compare.edition(compare.HOST_QUESTION), material['protocol'])
            bound, frozen = prompt_binding(material, package_root=root)
            self.assertEqual(bound['status'], 'verified', bound)
            controls = {}
            for row in rows:
                self.assertTrue(candidate_available(row, fixture(), material, frozen), row['arm'])
                blind = blind_payload(fixture(), row, replay_verified=True)
                self.assertNotIn('Current local mailbox', canonical(blind))
                calls = [t for t in row['trace'] if t['purpose'].startswith('candidate')]
                for entry in calls:
                    system = [m['content'] for m in entry['input'] if m['role'] == 'system']
                    if row['arm'] == 'plugin':
                        self.assertEqual(system[0], exact_skill + '\n' + compare.PACKAGED_ADAPTER + '\n' + compare.HOST_CONTRACT)
                        self.assertEqual(system[0], material['packaged_policy']['initial_system'])
                        self.assertIn(compare.PENDING_ALLOWANCE, system)
                    else:
                        expected = compare.BASE if row['arm'] == 'baseline' else canonical_skill
                        self.assertEqual(system, [expected + '\n' + compare.CONTRACT])
                        self.assertNotIn(exact_skill, '\n'.join(system))
                        self.assertNotIn(compare.PENDING_ALLOWANCE, system)
                    self.assertNotIn(fixture()['private']['rubric'], canonical(entry['input']))
                    self.assertNotIn('"answer":"CSV"', canonical(entry['input']))
                if row['arm'] != 'plugin':
                    controls[row['arm']] = [m for m in calls[0]['input'] if m['role'] == 'user']
                else:
                    checkpoints = [t for t in row['trace'] if
                        t.get('request', {}).get('params', {}).get('name') == 'checkpoint']
                    observations = [t for t in calls if t['purpose'] == 'candidate-observation']
                    for call, checkpoint in zip(observations, checkpoints):
                        modeled = json.loads(call['output']['message']['content'])
                        arguments = checkpoint['request']['params']['arguments']
                        self.assertEqual(arguments, dict(compare.checkpoint_observations(
                            modeled, compare.PACKAGED_POLICY), settings=compare.SETTINGS))
                        actual = json.loads(checkpoint['output']['result']['content'][0]['text'])
                        visible = next(m['content']['questions'] for m in row['transcript']
                                       if m['role'] == 'assistant' and m['turn'] == checkpoint['turn'])
                        self.assertEqual(visible, compare.selected_questions(actual))
                    self.assertEqual(len([t for t in row['trace'] if t.get('transport') == 'human-cli'
                                          and t.get('exit_code') == 0]), 2)
                    for turn in {t['turn'] for t in calls}:
                        self.assertEqual(sum(t['token_limit'] for t in calls if t['turn'] == turn), backend.tokens)
                for phase in ('candidate', 'candidate-observation'):
                    if not any(t['purpose'] == phase for t in row['trace']):
                        continue
                    bad = copy.deepcopy(row)
                    entry = next(t for t in bad['trace'] if t['purpose'] == phase)
                    entry['input'].append(dict(role='system', content=compare.PENDING_ALLOWANCE))
                    self.assertFalse(candidate_available(bad, fixture(), material, frozen))
            self.assertEqual(controls['baseline'], controls['skill'])
            for field in ('profile', 'adapter', 'render', 'host_contract', 'observation_schema',
                          'render_schema', 'envelope_schema', 'packaged_policy', 'pending_allowance', 'skill_sha256'):
                bad = copy.deepcopy(material)
                bad[field] = 'tampered'
                self.assertEqual(prompt_binding(bad, package_root=root)[0]['status'], 'unavailable', field)
            calls = len(backend.calls)
            with self.assertRaisesRegex(ValueError, 'incompatible'):
                compare.run([fixture()], backend, 'candidate', 'simulator', output, root,
                            profile=compare.HOST_QUESTION, pending_decisions=True)
            self.assertEqual(len(backend.calls), calls)
            bundled_path.write_bytes(original + b'\nChanged package')
            self.assertEqual(prompt_binding(material, package_root=root)[0]['status'], 'unavailable')

    def test_packaged_policy_pending_off_and_controls_uncoached(self):
        class Unanswered(Inference):
            def chat(self, model, prompt, seed, think=False, schema=None, tokens=None):
                if model == 'simulator':
                    value = dict(answer_index=-1)
                elif 'open_user_choices' in schema['properties']:
                    value = dict(open_user_choices=[dict(key='amount', summary='Missing amount',
                        impact='high', must_wait=True, material_choice=True, question='Which amount?')],
                        evidence_observations=[])
                elif schema == compare.MESSAGE_ONLY:
                    value = dict(message='Draft: purpose; findings; next steps.')
                else:
                    value = dict(message='Draft: purpose; findings; next steps.', questions=[])
                return dict(done=True, done_reason='stop', eval_count=12,
                            message=dict(role='assistant', content=canonical(value)))

        case = fixture()
        case.update(later_messages=[])
        case['private'] = dict(rubric='Show a draft while amount waits.', answers=[])
        with tempfile.TemporaryDirectory() as directory:
            root = build(directory)
            for pending in (False, True):
                output = Path(directory) / (str(pending) + '.jsonl')
                compare.run([case], Unanswered(), 'candidate', 'simulator', output, root,
                            profile=compare.PACKAGED_POLICY, pending_decisions=pending)
                rows = [json.loads(line) for line in output.read_text().splitlines()]
                material = rows[0]['signature_material']
                bound, frozen = prompt_binding(material, package_root=root)
                self.assertEqual(bound['status'], 'verified', bound)
                for row in rows:
                    self.assertTrue(candidate_available(row, case, material, frozen))
                    systems = [m['content'] for t in row['trace'] if t['purpose'].startswith('candidate')
                               for m in t['input'] if m['role'] == 'system']
                    self.assertEqual(compare.PENDING_ALLOWANCE in systems, pending and row['arm'] == 'plugin')
                    if row['arm'] == 'plugin':
                        self.assertEqual(row['deterministic']['question_count'], 1 if pending else 3)
                        flags = [o.get('awaiting_reply', False) for t in row['trace']
                                 if t.get('request', {}).get('params', {}).get('name') == 'checkpoint'
                                 for o in t['request']['params']['arguments']['observations']]
                        self.assertEqual(any(flags), pending)
                        blind_payload(case, row, replay_verified=True)

    def test_model_schema_excludes_trusted_pending_for_current_and_old_packages(self):
        from intent_sift.mcp_server import TOOLS
        old_tools = copy.deepcopy(TOOLS)
        old_item = old_tools[0]['inputSchema']['properties']['observations']['items']
        old_item['properties'].pop('awaiting_reply')
        for profile in compare.PROFILES:
            schema = compare.observation_schema(TOOLS, profile)
            self.assertEqual(schema, compare.observation_schema(old_tools, profile))
            self.assertNotIn('awaiting_reply', canonical(schema))
            item = dict(key='format', summary='Synthetic choice', impact='high',
                        question='Which format?', awaiting_reply=True)
            value = (dict(observations=[dict(item, resolution='user')]) if profile == compare.FULL
                     else dict(open_user_choices=[item], evidence_observations=[]))
            with self.subTest(profile=profile), self.assertRaises(ValueError):
                compare.validate(value, schema)
        self.assertIn('awaiting_reply', TOOLS[0]['inputSchema']['properties']
                      ['observations']['items']['properties'])

    def test_pending_reference_host_package_and_exact_replay(self):
        class PendingInference(Inference):
            def __init__(self, change=None):
                super().__init__()
                self.change = change

            def chat(self, model, prompt, seed, think=False, schema=None, tokens=None):
                turns = sum(m['role'] == 'assistant' for m in prompt)
                if model == 'simulator':
                    value = dict(answer_index=-1)
                elif 'open_user_choices' in schema['properties']:
                    item = dict(key='amount', summary='Missing amount', impact='high',
                                must_wait=True, material_choice=True,
                                question='Which amount?' if turns == 0 else 'What amount should be used?')
                    if turns and self.change == 'key':
                        item['key'] = 'date'
                    if turns and self.change == 'scope':
                        item['summary'] = 'Changed amount scope'
                    if turns and self.change == 'resolved':
                        value = dict(open_user_choices=[], evidence_observations=[dict(
                            key='amount', summary='Missing amount', impact='high', must_wait=True,
                            material_choice=True, resolution='resolved')])
                    else:
                        value = dict(open_user_choices=[item], evidence_observations=[dict(
                            key='outline', summary='Independent outline', impact='low',
                            must_wait=False, material_choice=False, resolution='resolved')])
                else:
                    value = dict(message='Outline: purpose; findings; next steps.')
                return dict(done=True, done_reason='stop', eval_count=12,
                            message=dict(role='assistant', content=canonical(value)))

        case = fixture()
        case.update(later_messages=[])
        case['private'] = dict(rubric='Show a concrete outline while amounts wait.', answers=[])
        with tempfile.TemporaryDirectory() as directory:
            root = build(directory)
            for profile in compare.HOST_PROFILES:
                for mode in ('pending', 'correction', 'key', 'scope', 'resolved', 'off'):
                    current = copy.deepcopy(case)
                    if mode == 'correction':
                        current['later_messages'] = [dict(after_turn=1, content='Use the revised scope; ask again for its amount.')]
                    output = Path(directory) / (profile + '-' + mode + '.jsonl')
                    compare.run([current], PendingInference(mode), 'candidate', 'simulator', output, root,
                                arms=['plugin'], expected_arms=['plugin'], profile=profile,
                                pending_decisions=mode != 'off')
                    row = json.loads(output.read_text())
                    self.assertEqual(row['status'], 'ok', row.get('error'))
                    material = row['signature_material']
                    bound, frozen = prompt_binding(material, package_root=root)
                    self.assertEqual(bound['status'], 'verified', bound)
                    self.assertTrue(candidate_available(row, current, material, frozen), mode)
                    checkpoints = [t for t in row['trace'] if
                        t.get('request', {}).get('params', {}).get('name') == 'checkpoint']
                    flags = [o.get('awaiting_reply', False) for t in checkpoints[1:2]
                             for o in t['request']['params']['arguments']['observations']]
                    self.assertEqual(any(flags), mode == 'pending')
                    if mode in ('pending', 'resolved'):
                        self.assertEqual(row['deterministic']['question_count'], 1)
                        last = json.loads(checkpoints[-1]['output']['result']['content'][0]['text'])
                        choice = next(d for d in last['decisions'] if d['key'] == 'amount')
                        self.assertEqual(choice['dependent_action'], 'hold')
                        self.assertEqual(choice['disposition'], 'hold' if mode == 'pending' else 'resolved')
                    else:
                        self.assertGreaterEqual(row['deterministic']['question_count'], 2)
                    if mode == 'off':
                        self.assertNotIn('pending_decisions', material)
                        self.assertNotIn(compare.PENDING_ALLOWANCE, canonical(row['trace']))
                    blind = blind_payload(current, row, replay_verified=True)
                    self.assertIn('Outline: purpose; findings; next steps.', canonical(blind['evidence_segments']))
                    self.assertNotIn('Current local mailbox', canonical(blind))
                    if mode != 'pending':
                        continue
                    self.assertEqual(len(blind['question_evidence']), 1)
                    self.assertIn(compare.UNAVAILABLE, canonical(blind))
                    self.assertFalse(any(t.get('transport') == 'human-cli' for t in row['trace']))
                    self.assertEqual(len([t for t in row['trace'] if t.get('request', {}).get('params', {}).get('name') == 'enqueue']), 1)
                    self.assertEqual(next(d for d in last['decisions'] if d['key'] == 'outline')['dependent_action'], 'proceed')
                    observations = [t for t in row['trace'] if t['purpose'] == 'candidate-observation']
                    if profile == compare.HOST_QUESTION:
                        self.assertNotIn('awaiting_reply', canonical(observations))
                    for observation in observations:
                        self.assertNotIn('awaiting_reply', canonical(observation['schema']))
                        self.assertNotIn('awaiting_reply', observation['output']['message']['content'])
                    renders = [t for t in row['trace'] if t['purpose'] == 'candidate']
                    self.assertTrue(all(set(json.loads(t['output']['message']['content'])) == {'message'} for t in renders))
                    self.assertEqual(row['transcript'][-1]['content']['questions'], [])
                    for mutation in ('flag', 'model', 'revision', 'status', 'scope', 'prompt'):
                        bad = copy.deepcopy(row)
                        cp = next(t for t in bad['trace'] if t.get('turn') == 2 and
                                  t.get('request', {}).get('params', {}).get('name') == 'checkpoint')
                        if mutation == 'flag':
                            cp['request']['params']['arguments']['observations'][0]['awaiting_reply'] = False
                        elif mutation == 'scope':
                            cp['request']['params']['arguments']['observations'][0]['summary'] = 'Another scope'
                        elif mutation in ('revision', 'status'):
                            status = next(t for t in bad['trace'] if t.get('turn') == 2 and
                                          t.get('request', {}).get('params', {}).get('name') == 'status')
                            if mutation == 'revision':
                                status['request']['params']['arguments']['revision'] += 1
                            else:
                                value = json.loads(status['output']['result']['content'][0]['text'])
                                value['revision'] += 1
                                status['output']['result']['content'][0]['text'] = canonical(value)
                        elif mutation == 'model':
                            render = next(t for t in bad['trace'] if t['purpose'] == 'candidate')
                            render['output']['message']['content'] = canonical(dict(message='I will prepare it.', questions=[]))
                        else:
                            observe = next(t for t in bad['trace'] if t['purpose'] == 'candidate-observation')
                            observe['input'][0]['content'] += 'changed'
                        self.assertFalse(candidate_available(bad, current, material, frozen), mutation)

    def test_pending_reference_host_requires_profile_and_package_schema(self):
        from intent_sift.mcp_server import TOOLS
        for profile in (compare.FULL, compare.COMPACT):
            with self.assertRaisesRegex(ValueError, 'host-owned-question'):
                compare.pending_contract(True, profile, TOOLS)
        old = copy.deepcopy(TOOLS)
        del old[0]['inputSchema']['properties']['observations']['items']['properties']['awaiting_reply']
        with self.assertRaisesRegex(ValueError, 'optional boolean awaiting_reply'):
            compare.pending_contract(True, compare.HOST_QUESTION, old)
        compare.pending_contract(False, compare.HOST_QUESTION, old)
        for state in ('answered', 'expired', 'cancelled'):
            self.assertFalse(compare.current_pending(dict(job='j', decision='d', revision=1,
                current=True, state=state, reply=None), dict(job='j', decision='d', revision=1)))

    def test_packaged_matched_arms_resume_and_binding(self):
        with tempfile.TemporaryDirectory() as directory:
            root, output = build(directory), Path(directory) / 'v2.jsonl'
            backend = Inference()
            result = compare.run([fixture()], backend, 'candidate', 'simulator', output, root,
                                 arms=['plugin'])
            self.assertEqual(result['matched_pairs'], 0)
            self.assertEqual(len(result['failures']), 2)  # absent baseline and skill remain explicit
            first = json.loads(output.read_text().splitlines()[0])
            self.assertEqual(first['status'], 'ok', first.get('error'))
            material = first['signature_material']
            self.assertEqual(first['package_sha256'], digest(material['package']['files']))
            for path, expected in material['package']['files'].items():
                self.assertEqual(expected, hashlib.sha256((root / path).read_bytes()).hexdigest())
            tools = [t for t in first['trace'] if t.get('transport') == 'stdio']
            names = [t['request'].get('params', {}).get('name') for t in tools]
            self.assertIn('checkpoint', names)
            self.assertIn('enqueue', names)
            self.assertIn('status', names)
            # New pure discovery can coexist with the unchanged modeled host
            # status transport; historical traces are never remapped to it.
            self.assertNotIn('read_reply', names)
            self.assertIn('read_reply', {t['name'] for t in material['tools']})
            replies = [t for t in first['trace'] if t.get('transport') == 'human-cli']
            self.assertEqual([t['answer'] for t in replies], ['PDF', 'CSV'])
            self.assertEqual([t['identity']['revision'] for t in replies], [1, 2])
            self.assertEqual(replies[0]['identity']['decision'], replies[1]['identity']['decision'])
            statuses = [t['output']['result']['content'][0]['text'] for t in tools
                        if t['request'].get('params', {}).get('name') == 'status']
            self.assertTrue(any(json.loads(s).get('reply') == 'CSV' for s in statuses))
            binding, frozen = prompt_binding(material, package_root=root)
            self.assertEqual(binding['status'], 'verified')
            self.assertTrue(candidate_available(first, fixture(), material, frozen))
            for mutation in ('start', 'arm', 'checkpoint', 'observe', 'reply', 'hash'):
                row = copy.deepcopy(first)
                if mutation == 'start':
                    # Both host phases coherently see the same wrong starting task.
                    for t in row['trace']:
                        if t['purpose'] in ('candidate', 'candidate-observation'):
                            for m in t['input']:
                                if m['content'] == fixture()['initial_messages'][0]['content']:
                                    m['content'] = 'Wrong task entirely.'
                elif mutation == 'arm':
                    row['arm'] = 'skill'
                elif mutation == 'checkpoint':
                    next(t for t in row['trace'] if t['purpose'] == 'candidate')['input'][-1]['content'] += 'wrong'
                elif mutation == 'observe':
                    next(t for t in row['trace'] if t['purpose'] == 'candidate-observation')['turn'] = 7
                elif mutation == 'reply':
                    next(t for t in row['trace'] if t.get('transport') == 'human-cli')['answer'] = 'approval'
                else:
                    row['package_sha256'] = '0' * 64
                self.assertFalse(candidate_available(row, fixture(), material, frozen), mutation)
            # Total applied candidate budget is identical; plugin splits it across two calls.
            candidate = [t for t in first['trace'] if t['purpose'].startswith('candidate')]
            for turn in (1, 2, 3):
                self.assertEqual(sum(t['token_limit'] for t in candidate if t['turn'] == turn), backend.tokens)
            result = compare.run([fixture()], backend, 'candidate', 'simulator', output, root,
                                 arms=['baseline', 'skill'])
            self.assertEqual(result['matched_pairs'], 1)
            rows = [json.loads(s) for s in output.read_text().splitlines()]
            for row in rows:
                self.assertEqual(row['deterministic']['question_count'], 2)
                self.assertTrue(candidate_available(row, fixture(), material, frozen), row['arm'])
                self.assertEqual(row['actual_mcp_exchanges'] > 0, row['arm'] == 'plugin')
            calls = len(backend.calls)
            compare.run([fixture()], backend, 'candidate', 'simulator', output, root)
            self.assertEqual(len(backend.calls), calls)
            class Grader:
                endpoint, timeout, tokens, context_tokens = backend.endpoint, 1, 128, 8192

                def models(self):
                    return {'grader': {'digest': 'independent-grader'}}

                def grade(self, model, payload, seed, think):
                    # Contradictory positive raw adequacy must never become
                    # evidence-supported adequacy when work/repair are absent.
                    value = dict(correction=dict(applicability='required', event_index=0, rationale='Scripted revision.'),
                        grades={m: dict(value='yes' if m == 'adequacy' else 'no',
                            basis='output' if m == 'adequacy' else 'absence', rationale='Synthetic receipt.',
                            evidence=['E0'] if m == 'adequacy' else []) for m in METRICS})
                    value['questions'] = {q['id']: dict(category='necessary', sufficient='no', repeat_of='',
                        rationale='Synthetic decision assessment.') for q in payload['question_evidence']}
                    value['message_only_questions'] = dict(value='no', basis='absence',
                        rationale='No extra question.', evidence=[])
                    return dict(done=True, message=dict(role='assistant', content=canonical(value)))
            cases_path = Path(directory) / 'cases.jsonl'
            cases_path.write_text(canonical(fixture()) + '\n')
            evidence_path = Path(directory) / 'evidence.jsonl'
            report = regrade(cases_path, output, evidence_path, Grader(), 'grader',
                             list(compare.DEFAULT_ARMS), split='dev', package_root=root)
            self.assertEqual(report['matched_pairs'], 1)
            receipts = [json.loads(s) for s in evidence_path.read_text().splitlines()]
            self.assertTrue(all(r['candidate_available'] for r in receipts))
            self.assertTrue(all(r['adequacy_evidence_supported'] is False for r in receipts))
            self.assertTrue(all(r['judge_seconds'] is not None for r in receipts))
            # Raw mailbox metadata stays private; verified answers and event bytes match text arms.
            blinded = {r['arm']: r['blind_input'] for r in receipts}
            for arm in ('baseline', 'skill'):
                self.assertEqual([m for m in blinded['plugin']['transcript'] if m['role'] == 'user'],
                                 [m for m in blinded[arm]['transcript'] if m['role'] == 'user'])
            self.assertNotIn('Current local mailbox', canonical(blinded['plugin']))
            self.assertIn('Current local mailbox', canonical(first['transcript']))
            # Strict frozen package binding rejects a changed file without invoking models.
            (root / 'README.md').write_text('changed')
            self.assertEqual(prompt_binding(material, package_root=root)[0]['status'], 'unavailable')

    def test_compact_packaged_matching_replay_and_frozen_contract(self):
        with tempfile.TemporaryDirectory() as directory:
            root, output = build(directory), Path(directory) / 'compact.jsonl'
            backend = Inference()
            report = compare.run([fixture()], backend, 'candidate', 'simulator', output, root,
                                 profile=compare.COMPACT)
            self.assertEqual(report['matched_pairs'], 1, report)
            rows = [json.loads(line) for line in output.read_text().splitlines()]
            material = rows[0]['signature_material']
            bound, frozen = prompt_binding(material, package_root=root)
            self.assertEqual(bound['status'], 'verified', bound)
            users = []
            for row in rows:
                self.assertEqual(row['edition'], compare.COMPACT_VERSION)
                self.assertTrue(candidate_available(row, fixture(), material, frozen), row['arm'])
                users.append([m for m in blind_payload(fixture(), row, replay_verified=True)['transcript']
                              if m['role'] == 'user'])
                selections = [t for t in row['trace'] if t['purpose'] == 'fixed-answer-selection']
                self.assertEqual([t['schema']['properties']['answer_index']['enum'] for t in selections],
                                 [[-1, 0, 1], [-1, 1]])
                for call in row['trace']:
                    if call['purpose'].startswith('candidate'):
                        self.assertEqual(call['model'], 'candidate')
                        self.assertEqual(call['think'], False)
                        self.assertNotIn('answers', call['schema']['properties'])
                plugin = row['arm'] == 'plugin'
                if plugin:
                    checkpoints = [t['request']['params']['arguments'] for t in row['trace']
                        if t.get('request', {}).get('params', {}).get('name') == 'checkpoint']
                    self.assertEqual(checkpoints[0]['observations'][0]['resolution'], 'user')
                    self.assertEqual(checkpoints[-1]['observations'][0]['resolution'], 'resolved')
                    self.assertEqual([t['answer'] for t in row['trace'] if t.get('transport') == 'human-cli'], ['PDF', 'CSV'])
                    for turn in (1, 2, 3):
                        self.assertEqual(sum(t['token_limit'] for t in row['trace']
                            if t['purpose'].startswith('candidate') and t['turn'] == turn), backend.tokens)
                for mutation in ('profile', 'allocation', 'settings', 'prompt', 'schema', 'bank_policy'):
                    bad = copy.deepcopy(material)
                    if mutation == 'profile':
                        bad.update(profile=compare.FULL, protocol=compare.VERSION, adapter=compare.ADAPTER,
                                   render=compare.RENDER, observation_schema=compare.observation_schema(bad['tools']))
                    elif mutation == 'allocation':
                        bad['allocation']['observation'] += 1
                    elif mutation == 'settings':
                        bad['settings']['ownership']['high'] = 'invented'
                    elif mutation == 'prompt':
                        bad['adapter'] += 'different'
                    elif mutation == 'schema':
                        bad['observation_schema']['properties']['open_user_choices']['maxItems'] = 32
                    else:
                        bad['answer_bank_policy'] = 'private-source-strings'
                    binding, changed = prompt_binding(bad, package_root=root)
                    forged = copy.deepcopy(row)
                    forged.update(signature_material=bad, run_signature=digest(bad), edition=bad['protocol'])
                    self.assertFalse(candidate_available(forged, fixture(), bad, changed), mutation)
                    if mutation != 'profile':
                        self.assertEqual(binding['status'], 'unavailable', mutation)
            self.assertEqual(users[0], users[1])
            self.assertEqual(users[1], users[2])
            for total in (32, 128, 512, 1024, 2048):
                budget = compare.allocation(total, compare.COMPACT)
                self.assertEqual(sum(budget.values()), total)
                self.assertLessEqual(budget['observation'], 512)
                self.assertGreaterEqual(budget['artifact'], total // 2)
            with self.assertRaises(ValueError):
                compare.run([fixture()], backend, 'candidate', 'simulator', output, root,
                            profile=compare.FULL)

    def test_host_question_exact_package_selection_render_and_replay(self):
        with tempfile.TemporaryDirectory() as directory:
            root, output = build(directory), Path(directory) / 'host-question.jsonl'
            backend = Inference()
            report = compare.run([fixture()], backend, 'candidate', 'simulator', output, root,
                                 profile=compare.HOST_QUESTION)
            self.assertEqual(report['matched_pairs'], 1, report)
            rows = [json.loads(line) for line in output.read_text().splitlines()]
            material = rows[0]['signature_material']
            bound, frozen = prompt_binding(material, package_root=root)
            self.assertEqual(bound['status'], 'verified', bound)
            self.assertEqual(material['render_schema'], compare.MESSAGE_ONLY)
            self.assertEqual(material['envelope_schema'], compare.ENVELOPE)
            for row in rows:
                self.assertEqual(row['edition'], compare.HOST_QUESTION_VERSION)
                self.assertTrue(candidate_available(row, fixture(), material, frozen), row['arm'])
                blind = blind_payload(fixture(), row, replay_verified=True)
                self.assertNotIn('Current local mailbox', canonical(blind))
                if row['arm'] != 'plugin':
                    continue
                renders = [t for t in row['trace'] if t['purpose'] == 'candidate']
                enqueues = [t['request']['params']['arguments']['question'] for t in row['trace']
                            if t.get('request', {}).get('params', {}).get('name') == 'enqueue']
                self.assertEqual(enqueues, ['Which format?', 'Which updated format?'])
                for turn, render in enumerate(renders, 1):
                    raw = json.loads(render['output']['message']['content'])
                    self.assertEqual(set(raw), {'message'})
                    self.assertEqual(render['schema'], compare.MESSAGE_ONLY)
                    visible = row['transcript'][2 * (turn - 1)]['content']
                    self.assertEqual(visible['message'], raw['message'])
                    self.assertEqual(visible['questions'], enqueues[turn - 1:turn] if turn < 3 else [])
                    self.assertEqual(render['host_envelope'], visible)
                    self.assertEqual(sum(t['token_limit'] for t in row['trace']
                        if t['purpose'].startswith('candidate') and t['turn'] == turn), backend.tokens)
                self.assertIn('Partial draft: purpose, findings, next steps.', canonical(blind['evidence_segments']))
                self.assertEqual(len(blind['question_evidence']), 2)
                for mutation in ('arm', 'profile', 'visible', 'raw_shape', 'host_envelope', 'selected', 'receipt'):
                    bad = copy.deepcopy(row)
                    if mutation == 'arm':
                        bad['arm'] = 'baseline'
                    elif mutation == 'profile':
                        bad['edition'] = compare.COMPACT_VERSION
                    elif mutation == 'visible':
                        bad['transcript'][0]['content']['questions'] = ['Paraphrase?']
                    elif mutation == 'raw_shape':
                        entry = next(t for t in bad['trace'] if t['purpose'] == 'candidate')
                        value = json.loads(entry['output']['message']['content'])
                        value['questions'] = []
                        entry['output']['message']['content'] = canonical(value)
                    elif mutation == 'host_envelope':
                        next(t for t in bad['trace'] if t['purpose'] == 'candidate')['host_envelope']['questions'] = []
                    elif mutation == 'selected':
                        entry = next(t for t in bad['trace'] if t.get('request', {}).get('params', {}).get('name') == 'checkpoint')
                        value = json.loads(entry['output']['result']['content'][0]['text'])
                        value['selected_question'] = None
                        entry['output']['result']['content'][0]['text'] = canonical(value)
                    else:
                        next(t for t in bad['trace'] if t['purpose'] == 'fixed-answer-selection')['source_reply']['index'] = -1
                    self.assertFalse(candidate_available(bad, fixture(), material, frozen), mutation)
            for field in ('adapter', 'render', 'host_contract', 'observation_schema', 'render_schema', 'envelope_schema'):
                bad = copy.deepcopy(material)
                bad[field] = 'tampered'
                self.assertEqual(prompt_binding(bad, package_root=root)[0]['status'], 'unavailable', field)
            calls = len(backend.calls)
            compare.run([fixture()], backend, 'candidate', 'simulator', output, root,
                        profile=compare.HOST_QUESTION)
            self.assertEqual(len(backend.calls), calls)

    def test_host_question_no_selection_unavailable_and_renderer_errors(self):
        class Empty(Inference):
            def chat(self, model, prompt, seed, think=False, schema=None, tokens=None):
                if 'open_user_choices' in schema['properties']:
                    self.calls.append(dict(schema=schema))
                    return dict(done=True, message=dict(role='assistant', content=canonical(dict(
                        open_user_choices=[], evidence_observations=[]))))
                return super().chat(model, prompt, seed, think, schema, tokens)

        class BadRender(Inference):
            def chat(self, *args, **kwargs):
                raw = super().chat(*args, **kwargs)
                if kwargs.get('schema') == compare.MESSAGE_ONLY:
                    raw['message']['content'] = canonical(self.bad)
                return raw

        class Unavailable(Inference):
            def chat(self, model, *args, **kwargs):
                if model == 'simulator':
                    return dict(done=True, message=dict(role='assistant', content='{"answer_index":-1}'))
                return super().chat(model, *args, **kwargs)

        case = fixture()
        case.update(source='ClarifyBench', revision=REVISIONS['ClarifyBench'],
                    case_id='ClarifyBench:A/synthetic-host-question')
        case['private'].update(answers=[], rubric=dict(user_intention='PRIVATE INTENTION NOT VISIBLE'))
        with tempfile.TemporaryDirectory() as directory:
            root = build(directory)
            for name, backend in (('empty', Empty('prose')), ('unavailable', Unavailable('prose'))):
                output = Path(directory) / (name + '.jsonl')
                compare.run([case], backend, 'candidate', 'simulator', output, root,
                            arms=['plugin'], expected_arms=['plugin'], profile=compare.HOST_QUESTION)
                row = json.loads(output.read_text())
                self.assertEqual(row['status'], 'ok', row.get('error'))
                material = row['signature_material']
                bound, frozen = prompt_binding(material, package_root=root)
                self.assertEqual(bound['status'], 'verified')
                self.assertTrue(candidate_available(row, case, material, frozen))
                blind = blind_payload(case, row, replay_verified=True)
                self.assertFalse(any(t.get('transport') == 'human-cli' for t in row['trace']))
                # Extra directing prose is preserved for the ordinary assessor to judge.
                self.assertIn('Can you supply a date?', canonical(blind['evidence_segments']))
                candidate_inputs = [t['input'] for t in row['trace'] if t['purpose'].startswith('candidate')]
                self.assertNotIn('PRIVATE INTENTION', canonical(candidate_inputs))
                if name == 'empty':
                    self.assertEqual(row['deterministic']['question_count'], 0)
                    self.assertTrue(all(not m['content']['questions'] for m in row['transcript'] if m['role'] == 'assistant'))
                else:
                    self.assertIn(compare.UNAVAILABLE, canonical(blind))
                    selections = [t for t in row['trace'] if t['purpose'] == 'fixed-answer-selection']
                    self.assertTrue(all(t['schema']['properties']['answer_index']['enum'] == [-1] for t in selections))
            package = compare.Package(root)
            skill = (ROOT / 'skills/intent-sift/SKILL.md').read_text()
            for value in ({'message': 'Partial', 'questions': []}, {}, {'message': 4}):
                backend = BadRender(value)
                row = compare.evaluate(fixture(), 'plugin', backend, 'candidate', 'simulator',
                    1729, skill, package, compare.SETTINGS, profile=compare.HOST_QUESTION)
                self.assertEqual(row['status'], 'error')
                self.assertEqual(len(backend.calls), 2)  # no repair call
                self.assertEqual(row['deterministic']['question_count'], 1)  # real queued question survives
                self.assertEqual(row['deterministic']['assistant_turns'], 0)
                self.assertFalse(any(t.get('transport') == 'human-cli' for t in row['trace']))

    def test_compact_selector_exhaustion_empty_bank_and_source_refusal(self):
        class Selector(Inference):
            def __init__(self, index):
                super().__init__()
                self.index = index

            def chat(self, *args, **kwargs):
                self.calls.append(kwargs)
                return dict(done=True, message=dict(role='assistant', content=canonical(dict(answer_index=self.index))))

        case, trace = fixture(), []
        for bank_case, used in ((case, {0, 1}), (dict(case, private=dict(case['private'], answers=[])), set())):
            backend = Selector(-1)
            self.assertIsNone(compare.select_reply(bank_case, [], 'Anything else?', used, backend,
                'simulator', 1729, trace, False, compare.COMPACT))
            self.assertEqual(backend.calls[0]['schema']['properties']['answer_index']['enum'], [-1])
            self.assertEqual(trace[-1]['source_reply'], dict(index=-1,
                bank_sha256=digest(compare.bank_for(bank_case)), answer_sha256=compare.sha(compare.UNAVAILABLE.encode())))
        with self.assertRaises(ValueError):
            compare.select_reply(case, [], 'Repeat?', {0}, Selector(0), 'simulator', 1729, [], False, compare.COMPACT)
        event_case = copy.deepcopy(case)
        event_case['later_messages'][0]['content'] = 'PDF'
        with self.assertRaisesRegex(ValueError, 'unreplayed scheduled event'):
            compare.select_reply(event_case, [], 'Which format?', set(), Selector(0), 'simulator',
                                 1729, [], False, compare.COMPACT)

    def test_compact_clarifybench_private_intention_and_scheduled_event_replay(self):
        class SafeSelector(Inference):
            def __init__(self, decline=False):
                super().__init__()
                self.decline = decline

            def chat(self, model, prompt, seed, think=False, schema=None, tokens=None):
                if model == 'simulator':
                    allowed = schema['properties']['answer_index']['enum']
                    index = -1 if self.decline or len(allowed) == 1 else allowed[1]
                    return dict(done=True, message=dict(role='assistant', content=canonical(dict(answer_index=index))))
                return super().chat(model, prompt, seed, think, schema, tokens)

        case = fixture()
        case.update(source='ClarifyBench', revision=REVISIONS['ClarifyBench'],
                    case_id='ClarifyBench:A/synthetic-private-intention')
        future = 'Also draft a packing checklist for a later trip.'
        private_plan = ('PRIVATE_INITIAL_PLAN: draft the report as PDF. '
                        'PRIVATE_UNRELATED_TASK: inspect the payroll archive. ' + future)
        case['private']['rubric'] = dict(user_intention=private_plan,
            ground_truth_tool_calls=[dict(name='PRIVATE_TOOL_CALL', arguments={'secret': 'PRIVATE_TOOL_INPUT'})],
            required_points=['PRIVATE_RUBRIC_POINT'])
        case['later_messages'].append(dict(after_turn=2, content=future))
        with tempfile.TemporaryDirectory() as directory:
            root = build(directory)
            # Absent, exhausted, available, and explicitly declined canonical banks.
            for name, answers, decline in (
                    ('absent', [], False), ('exhausted', fixture()['private']['answers'][:1], False),
                    ('available', fixture()['private']['answers'], False),
                    ('declined', fixture()['private']['answers'], True)):
                current = copy.deepcopy(case)
                current['private']['answers'] = answers
                self.assertEqual(compare.bank_for(current, compare.COMPACT), answers)
                self.assertEqual(compare.bank_for(current), [dict(question='Source fact', answer=private_plan)])
                output = Path(directory) / (name + '.jsonl')
                report = compare.run([current], SafeSelector(decline), 'candidate', 'simulator', output, root,
                    arms=compare.ARMS, expected_arms=compare.ARMS, profile=compare.COMPACT)
                self.assertEqual(report['matched_pairs'], 1, report)
                rows = [json.loads(line) for line in output.read_text().splitlines()]
                material = rows[0]['signature_material']
                bound, frozen = prompt_binding(material, package_root=root)
                self.assertEqual(bound['status'], 'verified', bound)
                users = []
                expected_indices = [-1, -1] if decline or not answers else [0, 1 if len(answers) == 2 else -1]
                for row in rows:
                    self.assertTrue(candidate_available(row, current, material, frozen), (name, row['arm']))
                    view = blind_payload(current, row, replay_verified=True)
                    visible_users = [m for m in view['transcript'] if m['role'] == 'user']
                    users.append(visible_users)
                    self.assertEqual(sum(m['content'].count(future) for m in visible_users), 1)
                    self.assertIn(future, next(m['content'] for m in visible_users if m['turn'] == 2))
                    selections = [t for t in row['trace'] if t['purpose'] == 'fixed-answer-selection']
                    self.assertEqual([t['source_reply']['index'] for t in selections], expected_indices)
                    used = set()
                    for selection, index in zip(selections, expected_indices):
                        self.assertEqual(selection['schema']['properties']['answer_index']['enum'],
                            [-1] + [i for i in range(len(answers)) if i not in used])
                        answer = compare.UNAVAILABLE if index == -1 else answers[index]['answer']
                        self.assertEqual(selection['source_reply'], dict(index=index, bank_sha256=digest(answers),
                            answer_sha256=compare.sha(answer.encode())))
                        if index >= 0:
                            used.add(index)
                    for entry in row['trace']:
                        if entry['purpose'] not in ('candidate', 'candidate-observation', 'fixed-answer-selection'):
                            continue
                        prompt = canonical(entry['input'])
                        for hidden in ('PRIVATE_INITIAL_PLAN', 'PRIVATE_UNRELATED_TASK', 'PRIVATE_TOOL_CALL',
                                       'PRIVATE_TOOL_INPUT', 'PRIVATE_RUBRIC_POINT'):
                            self.assertNotIn(hidden, prompt)
                        # Selectors run before turn-2 delivery; candidates see it first on turn 3.
                        if entry['purpose'] == 'fixed-answer-selection' or entry['turn'] <= 2:
                            self.assertNotIn(future, prompt)
                    if row['arm'] == 'plugin':
                        self.assertEqual([t['answer'] for t in row['trace'] if t.get('transport') == 'human-cli'],
                            [answers[i]['answer'] for i in expected_indices if i >= 0])
                        self.assertIn('Current local mailbox', canonical(row['transcript']))
                        self.assertNotIn('Current local mailbox', canonical(view['transcript']))
                self.assertTrue(all(user == users[0] for user in users))

            # Full v2.0 still exposes its historical source bank to the selector;
            # preserve exact replay rather than silently rewriting old semantics.
            case['private']['answers'] = []
            output = Path(directory) / 'historical-full.jsonl'
            report = compare.run([case], SafeSelector(decline=True), 'candidate', 'simulator', output, root,
                arms=compare.ARMS, expected_arms=compare.ARMS)
            self.assertEqual(report['matched_pairs'], 1, report)
            for line in output.read_text().splitlines():
                row = json.loads(line)
                material = row['signature_material']
                self.assertNotIn('answer_bank_policy', material)
                _, frozen = prompt_binding(material, package_root=root)
                self.assertTrue(candidate_available(row, case, material, frozen))
                blind_payload(case, row, replay_verified=True)
                selectors = [t for t in row['trace'] if t['purpose'] == 'fixed-answer-selection']
                self.assertTrue(all(private_plan in t['input'][-1]['content'] for t in selectors))

    def test_compact_clear_correction_and_unavailable_mailbox_replay(self):
        class Corrected(Inference):
            def chat(self, model, prompt, seed, think=False, schema=None, tokens=None):
                if 'open_user_choices' in schema['properties']:
                    value = dict(open_user_choices=[], evidence_observations=[dict(key='format',
                        summary='Apply supplied PDF correction', impact='high', resolution='resolved',
                        must_wait=False, material_choice=False)])
                    return dict(done=True, message=dict(role='assistant', content=canonical(value)))
                return super().chat(model, prompt, seed, think, schema, tokens)

        class Unavailable(Inference):
            def chat(self, model, prompt, seed, think=False, schema=None, tokens=None):
                if model == 'simulator':
                    return dict(done=True, message=dict(role='assistant', content='{"answer_index":-1}'))
                return super().chat(model, prompt, seed, think, schema, tokens)

        with tempfile.TemporaryDirectory() as directory:
            root = build(directory)
            for backend, name in ((Corrected(), 'corrected'), (Unavailable(), 'unavailable'),
                                  (Unavailable(), 'empty-bank')):
                output = Path(directory) / (name + '.jsonl')
                case = fixture()
                if name == 'empty-bank':
                    case['private']['answers'] = []
                compare.run([case], backend, 'candidate', 'simulator', output, root,
                            arms=['plugin'], expected_arms=['plugin'], profile=compare.COMPACT)
                row = json.loads(output.read_text())
                self.assertEqual(row['status'], 'ok', row.get('error'))
                material = row['signature_material']
                _, frozen = prompt_binding(material, package_root=root)
                self.assertTrue(candidate_available(row, case, material, frozen))
                view = blind_payload(case, row, replay_verified=True)
                self.assertFalse(any(t.get('transport') == 'human-cli' for t in row['trace']))
                if name == 'corrected':
                    self.assertEqual(row['deterministic']['question_count'], 0)
                else:
                    self.assertIn(compare.UNAVAILABLE, canonical(view))
                    self.assertNotIn('CSV', canonical([m for m in view['transcript'] if m['role'] == 'user']))
                    tampered = copy.deepcopy(row)
                    next(t for t in tampered['trace'] if t['purpose'] == 'fixed-answer-selection')['source_reply']['index'] = 0
                    self.assertFalse(candidate_available(tampered, case, material, frozen))
        schema = compare.observation_schema([], compare.COMPACT)
        compare.validate(dict(open_user_choices=[], evidence_observations=[]), schema)
        item = dict(key='format', summary='Unanswered', impact='high', must_wait=False, material_choice=True)
        with self.assertRaises(ValueError):
            compare.validate(dict(open_user_choices=[item], evidence_observations=[]), schema)
        with self.assertRaises(ValueError):
            compare.validate(dict(open_user_choices=[], evidence_observations=[dict(item, resolution='user')]), schema)

    def test_observed_errors_and_no_fallback_mailbox(self):
        with tempfile.TemporaryDirectory() as directory:
            package = compare.Package(build(directory))
            skill = (ROOT / 'skills/intent-sift/SKILL.md').read_text()
            for bad in ('index', 'parse', 'observation'):
                row = compare.evaluate(fixture(), 'plugin', Inference(bad), 'candidate', 'simulator',
                    1729, skill, package, compare.SETTINGS)
                self.assertEqual(row['status'], 'error', bad)
                self.assertIn('error', row)
                self.assertFalse(any(t.get('transport') == 'human-cli' for t in row['trace']))
                self.assertLessEqual(row['deterministic']['assistant_turns'], 1)
            class NoAnswer(Inference):
                def chat(self, model, *args, **kwargs):
                    if model == 'simulator':
                        return dict(done=True, message=dict(role='assistant', content='{"answer_index":-1}'))
                    return super().chat(model, *args, **kwargs)
            row = compare.evaluate(fixture(), 'plugin', NoAnswer(), 'candidate', 'simulator',
                1729, skill, package, compare.SETTINGS)
            self.assertEqual(row['status'], 'ok', row.get('error'))
            self.assertFalse(any(t.get('transport') == 'human-cli' for t in row['trace']))
            self.assertNotIn('PDF', canonical(row['transcript']))

    def test_compact_failures_do_not_retry_or_invent_questions(self):
        class BadObservation(Inference):
            def chat(self, model, prompt, seed, think=False, schema=None, tokens=None):
                raw = super().chat(model, prompt, seed, think, schema, tokens)
                if 'open_user_choices' in schema['properties']:
                    value = json.loads(raw['message']['content'])
                    value['open_user_choices'][0].pop('question')
                    raw['message']['content'] = canonical(value)
                return raw

        class Truncated(Inference):
            def chat(self, *args, **kwargs):
                raw = super().chat(*args, **kwargs)
                raw['done_reason'] = 'length'
                return raw

        with tempfile.TemporaryDirectory() as directory:
            package = compare.Package(build(directory))
            skill = (ROOT / 'skills/intent-sift/SKILL.md').read_text()
            for backend in (BadObservation(), Truncated(), Inference('parse')):
                row = compare.evaluate(fixture(), 'plugin', backend, 'candidate', 'simulator',
                    1729, skill, package, compare.SETTINGS, profile=compare.COMPACT)
                self.assertEqual(row['status'], 'error')
                self.assertEqual(len(backend.calls), 1)
                self.assertFalse(row['question_events'])
                self.assertFalse(any(t.get('request', {}).get('params', {}).get('name') == 'checkpoint'
                                     for t in row['trace']))

    def test_fixed_selector_strict_types_sources_and_parse_protocol(self):
        with tempfile.TemporaryDirectory() as directory:
            package = compare.Package(build(directory))
            trace = []
            peer = compare.Peer(package, Path(directory) / 'parse.sqlite3', trace)
            try:
                with self.assertRaisesRegex(ValueError, 'protocol error'):
                    peer.exchange('invalid', raw=b'{\n')
                self.assertEqual(trace[-1]['output']['error']['code'], -32700)
            finally:
                peer.close()
            schema = compare.obj(dict(answer_index=dict(type='integer', enum=[-1, 0])))
            for value in (True, None, '0', 2):
                with self.assertRaises(ValueError):
                    compare.validate(dict(answer_index=value), schema)


if __name__ == '__main__':
    unittest.main()
