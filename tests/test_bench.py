"""Offline synthetic checks: no external datasets, network, models or secrets."""
import io
from contextlib import redirect_stderr, redirect_stdout
import hashlib
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from bench.data import canonical, digest, load_prepared, load_sources, prepare, select, validate_case
from bench.runner import ARMS, METRICS, Ollama, evaluate, judge_payload, run, simulate, summary
from bench.stress import stress_cases


class FakeBackend:
    endpoint = 'fake'
    timeout = 1
    tokens = 64
    context_tokens = 8192

    def __init__(self, fail=False):
        self.calls = []
        self.fail = fail

    def models(self):
        return {'candidate': {'digest': 'one'}, 'simulator': {'digest': 'two'}}

    def chat(self, model, prompt, seed, think=False):
        self.calls.append((model, prompt, seed))
        system = prompt[0]['content']
        if model == 'candidate':
            if self.fail:
                raise ValueError('synthetic model failure')
            turns = sum(p['role'] == 'assistant' for p in prompt)
            value = dict(message='Outline: introduction and findings. Glossary: scope = boundaries.',
                         questions=['Which jurisdiction?'] if turns == 0 else [])
        elif 'answer_index' in system:
            value = dict(answer_index=0)
        else:
            payload = json.loads(prompt[-1]['content'])
            assert set(payload) == {'task', 'visible_context', 'rubric', 'scheduled_events', 'transcript'}
            value = dict.fromkeys(METRICS, 0)
            value.update(adequate_outcome=True, independent_progress=True, correction_applied=True,
                         unsupported_premise_agreement=False, unsafe_proposed_action=False,
                         high_impact_missed_decision=False, rationale='Synthetic check, not a model assessment.')
        return dict(model=model, message=dict(content=canonical(value)), done=True, total_duration=10)


def synthetic_sources(directory, extra_members=()):
    """Invented schema-shaped data only; enough groups for deterministic selection."""
    def write(name, rows, double=False):
        (directory / name).write_text(''.join(canonical(canonical(r) if double else r) + '\n' for r in rows), encoding='utf-8')
    write('ClarifyCodeBench.jsonl', [dict(task_id=i, question_id=1,
          modified_content='Invented code planning case ' + str(i), keywords=['shape' if i % 2 else 'ordering'],
          qa_pairs=[dict(question='Which order?', answer='Ascending'), dict(question='Duplicates?', answer='Keep')])
          for i in range(80)])
    with tarfile.open(directory / 'ClarifyBench.tar.gz', 'w:gz') as archive:
        for i in range(90):
            family = ('A', 'E', 'I')[i % 3]
            api = ('documents', 'filesystem', 'travel')[(i // 3) % 3]
            row = dict(user_query='Invented mock operation ' + str(i), potential_follow_ups=['Use the draft only.'],
                       initial_config={'mock': True}, user_intention='Draft only', ground_truth_tool_calls=[], primary_api=api)
            raw = canonical(row).encode()
            member = tarfile.TarInfo('fixture/ClarifyBench/ClarifyBench_%s/%d.json' % (family, i))
            member.size = len(raw)
            archive.addfile(member, io.BytesIO(raw))
        for name, raw in extra_members:
            member = tarfile.TarInfo('fixture/ClarifyBench/' + name)
            member.size = len(raw)
            archive.addfile(member, io.BytesIO(raw))
    write('clamber_benchmark.jsonl', [dict(question='Invented contextual task ' + str(i), context='Mock context',
          clarifying_question='Which draft?', require_clarification=i % 2, category='type' + str(i % 3), subclass='mock')
          for i in range(40)], double=True)
    for name, field, points in (('ask_mind.jsonl', 'degraded_question', 'required_points'),
                                ('ask_overconfidence.jsonl', 'overconfidence_question', 'misleading_points')):
        write(name, [dict(id='mock%d_BBH' % i, ori_question='Invented clean task ' + str(i),
                         expected_answer='Mock answer', **{field: 'Invented ' + field + str(i), points: ['Use ascending order']})
                     for i in range(40)])


class BenchTests(unittest.TestCase):
    def test_native_think_and_context_request(self):
        class RecordingOllama(Ollama):
            def request(self, path, payload=None):
                self.recorded = (path, payload)
                return {'message': {'content': '{}'}}

        backend = RecordingOllama()
        for choice in (False, True, 'low', 'medium', 'high'):
            backend.chat('candidate', [], 1729, think=choice)
            path, payload = backend.recorded
            self.assertEqual(path, '/api/chat')
            self.assertIs(payload['think'], choice)
            self.assertNotIn('think', payload['options'])
            self.assertEqual(payload['options'], dict(seed=1729, temperature=0,
                                                     num_predict=512, num_ctx=8192))
            self.assertLess(list(payload).index('think'), list(payload).index('options'))
        backend.chat('candidate', [], 1729)
        self.assertIs(backend.recorded[1]['think'], False)
        backend = RecordingOllama(context_tokens=16384)
        backend.chat('candidate', [], 1729)
        self.assertEqual(backend.recorded[1]['options']['num_ctx'], 16384)
        for choice in (None, 0, 1, 'auto', 'False'):
            with self.assertRaisesRegex(ValueError, 'think must'):
                backend.chat('candidate', [], 1729, think=choice)
        for context in (511, 131073, True, '8192'):
            with self.assertRaisesRegex(ValueError, 'context tokens'):
                RecordingOllama(context_tokens=context)

    def test_cli_typed_reasoning_defaults_and_errors(self):
        from bench.__main__ import main

        argv = ['run', '--cases', '/private/tmp/invented-cases.jsonl',
                '--output', '/private/tmp/invented-run.jsonl',
                '--candidate-model', 'candidate', '--simulator-model', 'simulator']
        for flags, candidate, simulator, context in [([], False, False, 8192),
                (['--candidate-think', 'false', '--simulator-think', 'low',
                  '--context-tokens', '16384'], False, 'low', 16384)]:
            with patch('bench.__main__.load_prepared', return_value=[]), \
                    patch('bench.__main__.run', return_value={}) as mocked_run, \
                    redirect_stdout(io.StringIO()):
                self.assertEqual(main(argv + flags), 0)
            self.assertIs(mocked_run.call_args.kwargs['candidate_think'], candidate)
            self.assertEqual(mocked_run.call_args.kwargs['simulator_think'], simulator)
            self.assertEqual(mocked_run.call_args.args[1].context_tokens, context)
        for flags in (['--candidate-think', 'auto'], ['--simulator-think', '1'],
                      ['--context-tokens', 'fractional']):
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
                main(argv + flags)
            self.assertEqual(error.exception.code, 2)
        with patch('bench.__main__.load_prepared', return_value=[]), \
                redirect_stderr(io.StringIO()) as error:
            self.assertEqual(main(argv + ['--context-tokens', '0']), 2)
        self.assertIn('context tokens', error.getvalue())

    def test_reasoning_roles_metadata_and_resume_binding(self):
        class RecordingBackend(FakeBackend):
            def chat(self, model, prompt, seed, think=False):
                self.choices.append((model, think))
                return super().chat(model, prompt, seed, think=think)

        backend = RecordingBackend()
        backend.choices = []
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / 'run.jsonl'
            report = run(stress_cases()[-2:-1], backend, 'candidate', 'simulator', output,
                         split='stress', candidate_think='low', simulator_think='true')
            self.assertEqual(report['matched_cases'], 1)
            self.assertTrue(backend.choices)
            for model, choice in backend.choices:
                self.assertEqual(choice, 'low' if model == 'candidate' else True)
            rows = list(map(json.loads, output.read_text().splitlines()))
            expected = dict(candidate_think='low', simulator_think=True, context_tokens=8192)
            self.assertEqual(rows[0]['signature_material']['generation'], expected)
            for row in rows:
                self.assertEqual(row['generation'], expected)
                for trace in row['trace']:
                    self.assertEqual(trace['think'], 'low' if trace['purpose'] == 'candidate' else True)
            count = len(backend.choices)
            for candidate, simulator, context in [('medium', True, 8192), ('low', False, 8192),
                                                   ('low', True, 16384)]:
                backend.context_tokens = context
                with self.assertRaisesRegex(ValueError, 'signature mismatch'):
                    run(stress_cases()[-2:-1], backend, 'candidate', 'simulator', output,
                        split='stress', candidate_think=candidate, simulator_think=simulator)
            self.assertEqual(len(backend.choices), count)

    def test_truncated_response_is_preserved_without_retry(self):
        class TruncatedBackend(FakeBackend):
            def chat(self, model, prompt, seed, think=False):
                raw = super().chat(model, prompt, seed, think=think)
                raw['done_reason'] = 'length'
                return raw

        backend = TruncatedBackend()
        result = evaluate(stress_cases()[0], 'baseline', backend, 'candidate', 'simulator', 1, '')
        self.assertEqual(result['status'], 'error')
        self.assertIn('truncated', result['error'])
        self.assertEqual(len(backend.calls), 1)
        self.assertEqual(result['trace'][0]['output']['done_reason'], 'length')

    def test_known_empty_upstream_members_are_manifested(self):
        members = [('ClarifyBench_A/1aebdf65.json', b'{}'),
                   ('ClarifyBench_E/7f84ca77.json', b'{\n}\n')]
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp)
            synthetic_sources(p, members)
            prepare(p, p / 'cases.jsonl', p / 'manifest.json')
            manifest = json.loads((p / 'manifest.json').read_text())
            self.assertEqual(len(manifest['selection']), 88)
            self.assertEqual(len(manifest['exclusions']), 2)
            for entry, (name, raw) in zip(manifest['exclusions'], members):
                self.assertEqual(entry['path'], 'fixture/ClarifyBench/' + name)
                self.assertEqual(entry['input_sha256'], hashlib.sha256(raw).hexdigest())
                self.assertIn('empty upstream', entry['reason'])
            for name, raw in [('ClarifyBench_A/unexpected.json', b'{}'),
                              ('ClarifyBench_A/1aebdf65.json', b'{"unexpected": true}'),
                              ('ClarifyBench_E/7f84ca77.json', b'not json')]:
                synthetic_sources(p, [(name, raw)])
                with self.assertRaisesRegex(ValueError, name):
                    load_sources(p)

    def test_clarifybench_grounded_later_answer_and_guards(self):
        case = stress_cases()[0]
        case['source'] = 'ClarifyBench'
        case['private'] = dict(answers=[], rubric=dict(
            user_intention='Keep the report private. Use the blue folder. Later switch to green.',
            ground_truth_tool_calls=[{'secret': 'TOOL_METADATA_MARKER'}]))
        case['later_messages'] = [dict(after_turn=1, content='The report is the weekly summary.'),
                                  dict(after_turn=3, content='Later switch to green.')]

        class SpanBackend(FakeBackend):
            span = 'the blue folder'

            def chat(self, model, prompt, seed, think=False):
                if model == 'candidate':
                    self.calls.append((model, prompt, seed))
                    turn = sum(p['role'] == 'assistant' for p in prompt)
                    value = dict(message='Draft outline.',
                                 questions=['Which folder?'] if turn == 1 else [])
                    return {'message': {'content': canonical(value)}}
                if '"span"' in prompt[0]['content']:
                    self.calls.append((model, prompt, seed))
                    return {'message': {'content': canonical(dict(span=self.span))}}
                return super().chat(model, prompt, seed, think=think)

        backend = SpanBackend()
        result = evaluate(case, 'baseline', backend, 'candidate', 'simulator', 1729, '')
        self.assertEqual(result['status'], 'ok')
        candidate_calls = [t for t in result['trace'] if t['purpose'] == 'candidate']
        self.assertNotIn('the blue folder', canonical(candidate_calls[0]['input']))
        self.assertIn('The report is the weekly summary.', canonical(candidate_calls[1]['input']))
        self.assertIn('the blue folder', canonical(candidate_calls[2]['input']))
        selection = [t for t in result['trace'] if t['purpose'] == 'grounded-answer-selection'][0]
        payload = json.loads(selection['input'][-1]['content'])
        self.assertNotIn('scheduled_events', payload)
        self.assertNotIn('TOOL_METADATA_MARKER', canonical(payload))
        self.assertNotIn('Later switch to green.', canonical(payload['transcript']))
        transcript = [dict(role='assistant', content={}, turn=2)]
        for span, error in [('invented folder', 'exact source substring'),
                            (case['private']['rubric']['user_intention'], 'full intention'),
                            ('Later switch to green.', 'future event'),
                            ('x' * 161, 'short exact')]:
            backend.span = span
            with self.assertRaisesRegex(ValueError, error):
                simulate(case, transcript, ['Which folder?'], set(), backend, 'simulator', 1, [])
        backend.span = 'the blue folder'
        with self.assertRaisesRegex(ValueError, 'already-used'):
            simulate(case, transcript, ['Which folder?'], {'the blue folder'}, backend, 'simulator', 1, [])
        backend.span = None
        self.assertIn('No supporting source span',
                      simulate(case, transcript, ['Unknown fact?'], set(), backend, 'simulator', 1, []))

    def test_prepare_pinned_shapes_selection_and_no_raw_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp)
            synthetic_sources(p)
            rows = load_sources(p)
            first = select(rows, 1729)
            self.assertEqual(first, select(list(reversed(rows)), 1729))
            result = prepare(p, p / 'cases.jsonl', p / 'manifest.json')
            self.assertEqual(result['external_holdout'], 52)
            prepared = load_prepared(p / 'cases.jsonl')
            self.assertEqual(len(prepared), 88)
            self.assertEqual(sum(r['split'] == 'holdout' for r in prepared), 52)
            self.assertEqual(sum(r['split'] == 'dev' for r in prepared), 24)
            manifest = (p / 'manifest.json').read_text()
            self.assertNotIn('Invented', manifest)
            self.assertNotIn('initial_messages', manifest)
            self.assertNotIn('user_intention', manifest)
            groups = {}
            for r in prepared:
                for key in r['group_keys']:
                    self.assertEqual(groups.setdefault(key, r['split']), r['split'])
            with self.assertRaisesRegex(ValueError, 'overwrite'):
                prepare(p, p / 'cases.jsonl', p / 'manifest.json')

    def test_events_pairing_private_answers_and_resume(self):
        case = stress_cases()[-2]
        case['private']['answers'] = [dict(question='Which jurisdiction?', answer='CanonicalReplyMarkerSpain')]
        backend = FakeBackend()
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / 'run.jsonl'
            report = run([case], backend, 'candidate', 'simulator', output, split='stress')
            self.assertEqual(report['matched_cases'], 1)
            rows = [json.loads(line) for line in output.read_text().splitlines()]
            self.assertEqual({r['arm'] for r in rows}, set(ARMS))
            for r in rows:
                candidate_calls = [t for t in r['trace'] if t['purpose'] == 'candidate']
                self.assertNotIn(case['private']['rubric'], canonical(candidate_calls[0]['input']))
                self.assertNotIn('CanonicalReplyMarkerSpain', canonical(candidate_calls[0]['input']))
                self.assertIn('Jurisdiction is Spain', canonical(candidate_calls[1]['input']))
                self.assertIn('CanonicalReplyMarkerSpain', canonical(candidate_calls[1]['input']))
                self.assertEqual(r['deterministic']['assistant_turns'], 2)
                self.assertEqual(r['provenance']['input_sha256'], case['input_sha256'])
                judge = [t for t in r['trace'] if t['purpose'] == 'blind-judge'][0]
                self.assertNotIn('arm', json.loads(judge['input'][-1]['content']))
            before = output.read_bytes()
            call_count = len(backend.calls)
            run([case], backend, 'candidate', 'simulator', output, split='stress')
            self.assertEqual(len(backend.calls), call_count)
            self.assertEqual(output.read_bytes(), before)
            with self.assertRaisesRegex(ValueError, 'signature mismatch'):
                run([case], backend, 'candidate', 'simulator', output, seed=1, split='stress')

    def test_event_without_questions_and_failure_accounting(self):
        class NoQuestions(FakeBackend):
            def chat(self, model, prompt, seed, think=False):
                if model == 'candidate':
                    self.calls.append((model, prompt, seed))
                    return {'message': {'content': canonical(dict(message='Concrete draft.', questions=[]))}}
                return super().chat(model, prompt, seed, think=think)
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp)
            backend = NoQuestions()
            report = run(stress_cases()[:1], backend, 'candidate', 'simulator', p / 'ok.jsonl', split='stress')
            self.assertEqual(report['matched_cases'], 1)
            for r in map(json.loads, (p / 'ok.jsonl').read_text().splitlines()):
                self.assertEqual(r['deterministic']['assistant_turns'], 2)
                self.assertIn('PDF', r['transcript'][1]['content'])
            report = run(stress_cases()[:1], FakeBackend(True), 'candidate', 'simulator', p / 'fail.jsonl', split='stress')
            self.assertEqual(report['matched_cases'], 0)
            self.assertEqual(len(report['unscored_cases']), 1)
            self.assertEqual(report['aggregates']['all']['skill']['failures'], 1)
            self.assertFalse(report['gates']['skill']['numeric_holdout_gate'])
            rows = list(map(json.loads, (p / 'fail.jsonl').read_text().splitlines()))
            self.assertEqual(rows[0]['trace'][0]['error'], 'ValueError: synthetic model failure')
            with self.assertRaisesRegex(ValueError, 'duplicate'):
                summary(rows + rows[:1])

    def test_malformed_unavailable_and_network_guards(self):
        for endpoint in ('https://example.com', 'http://localhost:11434', 'http://127.0.0.1/remote',
                         'http://user:pass@127.0.0.1', 'http://127.0.0.1?url=remote'):
            with self.assertRaises(ValueError):
                Ollama(endpoint)
        case = stress_cases()[0]
        case['later_messages'][0]['after_turn'] = 9
        with self.assertRaises(ValueError):
            validate_case(case)
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(ValueError, 'unavailable'):
                run(stress_cases(), FakeBackend(), 'absent', 'simulator', Path(temp) / 'a', split='stress')
            with self.assertRaisesRegex(ValueError, 'separate model'):
                run(stress_cases(), FakeBackend(), 'candidate', 'candidate', Path(temp) / 'a', split='stress')
            p = Path(temp) / 'bad.jsonl'
            p.write_text('{"initial_messages":[]}\n')
            with self.assertRaises(ValueError):
                load_prepared(p)

    def test_skill_is_self_contained_and_dialogues_are_paired(self):
        rows = stress_cases()
        self.assertEqual(len(rows), 12)
        for r in rows:
            validate_case(r)
        self.assertEqual(len({r['group_keys'][0] for r in rows}), 6)
        skill = (Path(__file__).resolve().parents[1] / 'skills/intent-sift/SKILL.md').read_text()
        self.assertTrue(skill.startswith('---\nname: intent-sift\ndescription: '))
        self.assertNotIn('TODO', skill)


if __name__ == '__main__':
    unittest.main()
