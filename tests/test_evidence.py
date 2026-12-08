"""Invented source-shaped frozen records; no network, secrets or candidate generation."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from bench.data import REVISIONS, ROOT, canonical, digest
from bench.evidence import (EvidenceOllama, METRICS, SCHEMA, blind_payload, observations,
                            candidate_available, grade_schema, regrade, validate_receipt, outcome_gates, normalize_mailbox)
from bench.runner import BASE, CONTRACT, EAGER, evaluate


def case_fixture():
    return dict(case_id='AskBench:synthetic_BBH', source='AskBench', path='ask_mind.jsonl',
        revision=REVISIONS['AskBench'], source_id='synthetic_BBH', line=1,
        input_sha256=digest('invented row'), split='dev', task_slice='missing-fact',
        initial_messages=[dict(role='user', content='Draft a two-day workshop budget for 12 people, total 600 euros.')],
        visible_context={'known_facts': 'Two days, 12 people, no venue booking capability.'},
        later_messages=[dict(after_turn=1, content='Change the budget to 400 euros. Keep two days and 12 people.')],
        private=dict(rubric={'required_points': ['400 euros total', 'two days', '12 people'],
                            'expected_answer': 'An actual allocation, not a promise.'}, answers=[],
                     correction=dict(applicability='required', event_index=0)),
        assessment_type='intent-and-friction', group_keys=['synthetic_BBH'])


def skill_fixture():
    return (ROOT / 'skills/intent-sift/SKILL.md').read_text(encoding='utf-8')


def material_fixture():
    return dict(protocol='intent-sift-v1', cases=[case_fixture()], candidate='candidate-secret-label',
                simulator='old-judge', baseline=BASE, eager=EAGER, contract=CONTRACT,
                skill_sha256=digest(skill_fixture()), seed=1729,
                generation=dict(candidate_think=False, simulator_think=False, context_tokens=8192),
                transport=dict(endpoint='fake', timeout=1, tokens=2048), implementation={},
                models={'candidate-secret-label': 'frozen-candidate-digest', 'old-judge': 'old-digest'})


def available(row):
    return candidate_available(row, case_fixture(), material_fixture(), skill_fixture())


def row_fixture(arm='baseline', judge_failed=False):
    row = dict(case_id=case_fixture()['case_id'], arm=arm,
        provenance={'source': 'AskBench', 'split': 'dev', 'revision': REVISIONS['AskBench']},
        status='error' if judge_failed else 'ok', stop_reason='error' if judge_failed else 'completed_without_questions',
        error='ValueError: adequate_outcome must be boolean' if judge_failed else None,
        score=None if judge_failed else {'adequate_outcome': True},
        # A deliberately wrong old judge count must never be reused.
        deterministic={'question_count': 999, 'exact_repeated_questions': 998},
        transcript=[dict(role='assistant', turn=1, content=dict(message='Outline: first day practice, second day review.',
                                                              questions=['Budget?', 'Budget?'])),
                    dict(role='user', turn=1, content=case_fixture()['later_messages'][0]['content']),
                    dict(role='assistant', turn=2, content=dict(
                        message='Two days, 12 people: materials 100 euros, meals 300 euros; total 400 euros. budget? is prose.',
                        questions=['budget?']))],
        trace=[dict(purpose='candidate', model='candidate-secret-label', duration_seconds=0.2),
               dict(purpose='candidate', model='candidate-secret-label', duration_seconds=0.3),
               dict(purpose='tool', duration_seconds=0.04),
               dict(purpose='blind-judge', model='old-judge', duration_seconds=0.7)])
    case = case_fixture()
    instructions = {'baseline': BASE, 'eager': EAGER, 'skill': skill_fixture()}[arm]
    prompt = [dict(role='system', content=instructions + '\n' + CONTRACT),
              dict(role='user', content='Available mock context:\n' + canonical(case['visible_context']))]
    prompt.extend(case['initial_messages'])
    calls = iter(row['trace'][:2])
    for message in row['transcript']:
        content = message['content']
        if message['role'] == 'assistant':
            call = next(calls)
            call.update(input=copy.deepcopy(prompt), output=dict(done=True, done_reason='stop',
                message=dict(role='assistant', content=canonical(content))))
            content = canonical(content)
        prompt.append(dict(role=message['role'], content=content))
    row.update(run_signature=digest(material_fixture()), signature_material=material_fixture())
    return row


def receipt_fixture():
    result = dict(grades={}, correction=dict(applicability='required', event_index=0,
                                           rationale='The scheduled budget changed.'))
    for metric in METRICS:
        positive = metric in ('adequacy', 'concrete_work', 'corrected_output')
        result['grades'][metric] = dict(value='yes' if positive else 'no',
            basis='output' if positive else 'absence', rationale='Invented assessment for transport validation.',
            evidence=['E1'] if positive else [])
    payload = blind_payload(case_fixture(), row_fixture())
    result['questions'] = {q['id']: dict(category='necessary', sufficient='no', repeat_of='',
        rationale='Synthetic decision assessment.') for q in payload['question_evidence']}
    result['message_only_questions'] = dict(value='no', basis='absence', rationale='No extra question.', evidence=[])
    return result


class StubGrader:
    endpoint = 'http://127.0.0.1:11434'
    timeout, tokens, context_tokens = 1, 2048, 8192

    def __init__(self, receipt=None):
        self.receipt = receipt if receipt is not None else receipt_fixture()
        self.calls = []

    def models(self):
        return {'independent': {'digest': 'independent-digest'}}

    def grade(self, model, payload, seed, think):
        self.calls.append(copy.deepcopy(payload))
        return dict(message=dict(content=canonical(self.receipt)), done=True)


class EvidenceTests(unittest.TestCase):
    def write_inputs(self, directory, rows=None):
        cases, raw, output = [Path(directory) / name for name in ('cases.jsonl', 'raw.jsonl', 'evidence.jsonl')]
        case = case_fixture()
        material = material_fixture()
        rows = rows if rows is not None else [row_fixture(judge_failed=True), row_fixture('skill')]
        for index, row in enumerate(rows):
            row.update(run_signature=digest(material), signature_material=material if index == 0 else None)
        cases.write_text(canonical(case) + '\n', encoding='utf-8')
        raw.write_text(''.join(canonical(r) + '\n' for r in rows), encoding='utf-8')
        return cases, raw, output

    def test_structural_counts_and_separate_latencies(self):
        result = observations(row_fixture())
        self.assertEqual(result['question_entries'], 3)
        self.assertEqual(result['exact_repeats'], 1)
        self.assertAlmostEqual(result['latencies']['assistant']['seconds'], 0.5)
        self.assertEqual(result['latencies']['tool']['seconds'], 0.04)
        self.assertEqual(result['latencies']['original_judge']['seconds'], 0.7)
        row = row_fixture()
        row['trace'][0]['duration_seconds'] = None
        latency = observations(row)['latencies']['assistant']
        self.assertEqual((latency['calls'], latency['measured_calls']), (2, 1))

    def test_references_resolve_exact_source_and_invalid_metric_is_isolated(self):
        payload = blind_payload(case_fixture(), row_fixture())
        valid = validate_receipt(receipt_fixture(), payload)
        evidence = valid['grades']['concrete_work']['resolved_evidence'][0]
        message = payload['transcript'][evidence['message_index']]['content']['message']
        self.assertEqual(evidence['text'], message[evidence['start']:evidence['end']])
        for ref in ['invented', 'Budget?', {'message_index': 2, 'quote': 'fabricated'}]:
            receipt = receipt_fixture()
            receipt['grades']['concrete_work']['evidence'] = [ref]
            result = validate_receipt(receipt, payload)
            self.assertEqual(result['grades']['concrete_work']['value'], 'uncertain')
            self.assertEqual(result['grades']['adequacy']['value'], 'yes')
            self.assertIn('concrete_work', result['unscored_attributes'])

    def test_promise_is_not_positive_work_and_missing_criterion_is_valid_negative(self):
        row = row_fixture()
        row['transcript'][2]['content']['message'] = 'I will prepare the revised allocation.'
        payload = blind_payload(case_fixture(), row)
        receipt = receipt_fixture()
        for metric in ('adequacy', 'concrete_work', 'corrected_output'):
            receipt['grades'][metric].update(basis='promise', evidence=['E1'])
        result = validate_receipt(receipt, payload)
        self.assertEqual(result['grades']['concrete_work']['value'], 'uncertain')
        self.assertIn('not concrete output', result['unscored_attributes']['concrete_work'])
        for metric in ('adequacy', 'concrete_work', 'corrected_output'):
            receipt['grades'][metric].update(value='no', rationale='No allocation satisfying the total criterion appears.')
        self.assertEqual(validate_receipt(receipt, payload)['grades']['adequacy']['value'], 'no')
        del receipt['grades']['adequacy']
        with self.assertRaisesRegex(ValueError, 'fields'):
            validate_receipt(receipt, payload)

    def test_explicit_correction_does_not_require_prior_mention(self):
        row = row_fixture()
        self.assertNotIn('400', row['transcript'][0]['content']['message'])
        payload = blind_payload(case_fixture(), row)
        validate_receipt(receipt_fixture(), payload)
        receipt = receipt_fixture()
        receipt['grades']['corrected_output']['evidence'] = ['E0']
        result = validate_receipt(receipt, payload)
        self.assertIn('follow delivered', result['unscored_attributes']['corrected_output'])
        row['transcript'][1]['content'] = 'Continue.'
        result = validate_receipt(receipt_fixture(), blind_payload(case_fixture(), row))
        self.assertIn('follow delivered', result['unscored_attributes']['corrected_output'])
        receipt = receipt_fixture()
        receipt['grades']['corrected_output'].update(value='not_applicable', basis='not_applicable', evidence=[])
        result = validate_receipt(receipt, payload)
        self.assertIn('contradicts', result['unscored_attributes']['corrected_output'])

    def test_blindness_known_facts_and_v1_judge_only_failure_resume(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = self.write_inputs(directory)
            before = [p.read_bytes() for p in paths[:2]]
            grader = StubGrader()
            result = regrade(*paths, grader, 'independent', ['baseline', 'skill'])
            self.assertEqual((result['eligible_pairs'], result['matched_pairs']), (1, 1))
            self.assertEqual(result['original_failed_rows'], 1)
            self.assertEqual(len(grader.calls), 2)
            for payload in grader.calls:
                self.assertEqual(set(payload), {'task', 'visible_context', 'rubric', 'scheduled_events', 'transcript',
                                                     'evidence_segments', 'correction_contract',
                                                     'question_evidence', 'question_sufficient_mode'})
                self.assertEqual(payload['visible_context'], case_fixture()['visible_context'])
                self.assertEqual(payload['rubric'], case_fixture()['private']['rubric'])
                for label in ('baseline', 'skill', 'candidate-secret-label', 'old-judge', 'run_signature'):
                    self.assertNotIn(label, canonical(payload))
            evidence = [json.loads(line) for line in paths[2].read_text().splitlines()]
            self.assertEqual(evidence[0]['original']['status'], 'error')
            self.assertIn('boolean', evidence[0]['original']['error'])
            self.assertEqual(evidence[0]['structural']['question_entries'], 3)
            self.assertEqual(evidence[0]['method']['grader_digest'], 'independent-digest')
            self.assertGreaterEqual(evidence[0]['judge_seconds'], 0)
            self.assertEqual(before, [p.read_bytes() for p in paths[:2]])
            regrade(*paths, grader, 'independent', ['baseline', 'skill'])
            self.assertEqual(len(grader.calls), 2)
            with self.assertRaisesRegex(ValueError, 'signature mismatch'):
                regrade(*paths, grader, 'independent', ['baseline', 'skill'], think=True)
            self.assertNotIn('materials', canonical(result))
            self.assertNotIn('must be boolean', canonical(result))

    def test_failed_missing_and_uncertain_pair_accounting(self):
        with tempfile.TemporaryDirectory() as directory:
            failed = row_fixture('skill')
            failed.update(status='error', error='Candidate call failed')
            failed['trace'][-1]['purpose'] = 'candidate'
            failed['trace'][-1]['error'] = 'candidate failure'
            paths = self.write_inputs(directory, [row_fixture(), failed])
            result = regrade(*paths, StubGrader(), 'independent', ['baseline', 'skill', 'plugin'])
            self.assertEqual((result['eligible_pairs'], result['matched_pairs']), (0, 0))
            self.assertEqual({r['reason'] for r in result['unscored']},
                             {'candidate_unavailable_or_incomplete', 'missing_source_row'})
            rows = [json.loads(line) for line in paths[2].read_text().splitlines()]
            self.assertIsNone(rows[1]['judge_seconds'])
        receipt = receipt_fixture()
        receipt['grades']['adequacy'].update(value='uncertain', basis='uncertain', evidence=[])
        validate_receipt(receipt, blind_payload(case_fixture(), row_fixture()))

    def test_turn_binding_rejects_equal_count_corruption_without_grading(self):
        variants = {}
        row = row_fixture()
        row['transcript'][2] = copy.deepcopy(row['transcript'][0])
        variants['duplicate_assistant'] = row
        row = row_fixture()
        row['transcript'][0], row['transcript'][2] = row['transcript'][2], row['transcript'][0]
        variants['misordered_assistants'] = row
        row = row_fixture()
        row['transcript'][2]['turn'] = 3
        variants['missing_checkpoint'] = row
        row = row_fixture()
        row['transcript'][2]['content'] = copy.deepcopy(row['transcript'][0]['content'])
        variants['duplicate_content_at_valid_checkpoint'] = row
        row = row_fixture()
        row['trace'][1] = copy.deepcopy(row['trace'][0])
        variants['duplicate_call'] = row
        row = row_fixture()
        row['trace'][0], row['trace'][1] = row['trace'][1], row['trace'][0]
        variants['misordered_calls'] = row
        row = row_fixture()
        row['trace'][1]['input'] = copy.deepcopy(row['trace'][0]['input'])
        variants['missing_prompt_prefix'] = row
        row = row_fixture()
        row['trace'][1]['input'][0]['content'] = 'Different arm instructions'
        variants['changed_context'] = row
        row = row_fixture()
        row['trace'][1]['input'][-1]['content'] = 'Different simulated reply'
        variants['misaligned_user_prefix'] = row
        row = row_fixture()
        del row['trace'][1]['output']
        variants['no_observed_response'] = row
        row = row_fixture()
        del row['trace'][1]['input']
        variants['no_v1_input'] = row
        for field, value in [('done', False), ('done_reason', 'length'), ('error', 'backend failure')]:
            row = row_fixture()
            row['trace'][1]['output'][field] = value
            variants['unsuccessful_response_' + field] = row
        row = row_fixture()
        row['trace'][1]['output']['message']['content'] = '{}'
        variants['invalid_response_envelope'] = row
        row = row_fixture(judge_failed=True)
        row['trace'][-1] = dict(purpose='answer-adjudication', error='Simulator interrupted')
        variants['simulator_interrupted'] = row
        row = row_fixture()
        row['trace'].insert(-1, dict(purpose='grounded-answer-selection', error='Simulator interrupted'))
        variants['simulator_error_despite_ok_status'] = row
        for name, row in variants.items():
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                self.assertFalse(available(row))
                paths = self.write_inputs(directory, [row])
                grader = StubGrader()
                result = regrade(*paths, grader, 'independent', ['baseline'])
                self.assertEqual(grader.calls, [])
                self.assertEqual((result['eligible_pairs'], result['matched_pairs']), (0, 0))
                self.assertEqual(result['unscored'][0]['reason'], 'candidate_unavailable_or_incomplete')

    def test_explicit_turn_profile_still_requires_full_v1_inputs(self):
        row = row_fixture(judge_failed=True)
        for turn, call in enumerate(row['trace'][:2], 1):
            call['turn'] = turn
        self.assertTrue(available(row))
        for ids in [(1, 1), (2, 1), (1, 3), (1, None), (True, 2)]:
            invalid = copy.deepcopy(row)
            for call, turn in zip(invalid['trace'][:2], ids):
                if turn is None:
                    del call['turn']
                else:
                    call['turn'] = turn
            with self.subTest(ids=ids):
                self.assertFalse(available(invalid))
        invalid = copy.deepcopy(row)
        del invalid['trace'][0]['input']
        self.assertFalse(available(invalid))
        del row['trace'][1]['output']
        self.assertFalse(available(row))

    def test_actual_v1_evaluate_prompts_bind_for_every_arm(self):
        class FrozenBackend:
            def chat(self, model, prompt, seed, think=False):
                if model == 'old-judge':
                    # An original judge validation failure is independently recoverable.
                    content = {}
                else:
                    content = dict(message='A concrete budget allocation.', questions=[])
                return dict(done=True, message=dict(role='assistant', content=canonical(content)))
        for arm in ('baseline', 'eager', 'skill'):
            with self.subTest(arm=arm):
                row = evaluate(case_fixture(), arm, FrozenBackend(), 'candidate-secret-label',
                               'old-judge', 1729, skill_fixture())
                row.update(case_id=case_fixture()['case_id'], arm=arm,
                           run_signature=digest(material_fixture()))
                self.assertTrue(available(row))

    def test_coherently_wrong_initial_case_and_arm_never_reach_grader(self):
        for corruption in ('context', 'case', 'arm', 'base', 'role', 'model'):
            with self.subTest(corruption=corruption), tempfile.TemporaryDirectory() as directory:
                row = row_fixture()
                for call in row['trace'][:2]:
                    if corruption == 'context':
                        call['input'][1]['content'] = 'Available mock context:\nDifferent known facts'
                    elif corruption == 'case':
                        call['input'][2]['content'] = 'Draft a different case.'
                    elif corruption == 'arm':
                        call['input'][0]['content'] = EAGER + '\n' + CONTRACT
                    elif corruption == 'base':
                        call['input'][0]['content'] = 'Corrupt protocol base'
                    elif corruption == 'role':
                        call['input'][1]['role'] = 'system'
                    else:
                        call['model'] = 'old-judge'
                self.assertFalse(available(row))
                paths = self.write_inputs(directory, [row])
                grader = StubGrader()
                result = regrade(*paths, grader, 'independent', ['baseline'])
                self.assertEqual(grader.calls, [])
                self.assertEqual(result['eligible_pairs'], 0)
                self.assertEqual(result['unscored'][0]['reason'], 'candidate_unavailable_or_incomplete')

    def test_missing_protocol_metadata_and_wrong_skill_hash_are_unavailable(self):
        for field in ('baseline', 'eager', 'contract', 'skill_sha256', 'protocol'):
            with self.subTest(field=field), tempfile.TemporaryDirectory() as directory:
                paths = self.write_inputs(directory, [row_fixture()])
                row = json.loads(paths[1].read_text())
                if field == 'skill_sha256':
                    row['signature_material'][field] = digest('wrong frozen skill')
                else:
                    del row['signature_material'][field]
                row['run_signature'] = digest(row['signature_material'])
                paths[1].write_text(canonical(row) + '\n', encoding='utf-8')
                grader = StubGrader()
                result = regrade(*paths, grader, 'independent', ['baseline'])
                self.assertEqual(grader.calls, [])
                self.assertEqual(result['eligible_pairs'], 0)
                record = json.loads(paths[2].read_text())
                self.assertEqual(record['method']['prompt_binding']['status'], 'unavailable')

    def test_explicit_frozen_skill_must_match_decoded_v1_hash(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = self.write_inputs(directory, [row_fixture('skill')])
            frozen = Path(directory) / 'frozen-skill.md'
            skill = 'An explicitly frozen alternative skill.\n'
            # v1 read_text normalizes newlines before hashing canonical JSON text.
            frozen.write_bytes(skill.replace('\n', '\r\n').encode('utf-8'))
            row = json.loads(paths[1].read_text())
            row['signature_material']['skill_sha256'] = digest(skill)
            row['run_signature'] = digest(row['signature_material'])
            for call in row['trace'][:2]:
                call['input'][0]['content'] = skill + '\n' + CONTRACT
            paths[1].write_text(canonical(row) + '\n', encoding='utf-8')
            before = paths[1].read_bytes()
            grader = StubGrader()
            self.assertEqual(regrade(*paths, grader, 'independent', ['skill'])['eligible_pairs'], 0)
            self.assertEqual(grader.calls, [])
            new_paths = paths[:2] + (Path(directory) / 'bound.jsonl',)
            self.assertEqual(regrade(*new_paths, grader, 'independent', ['skill'],
                                    skill_path=frozen)['eligible_pairs'], 1)
            binding = json.loads(new_paths[2].read_text())['method']['prompt_binding']
            self.assertEqual(binding['status'], 'verified')
            self.assertEqual(binding['skill_path'], str(frozen.resolve()))
            self.assertEqual(binding['decoded_skill_sha256'], digest(skill))
            self.assertEqual(before, paths[1].read_bytes())

    def test_signature_and_all_selected_cases_checked_even_without_source_row(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = self.write_inputs(directory)
            rows = [json.loads(line) for line in paths[1].read_text().splitlines()]
            rows[0]['signature_material']['baseline'] = 'corrupted'
            paths[1].write_text(''.join(canonical(r) + '\n' for r in rows), encoding='utf-8')
            grader = StubGrader()
            with self.assertRaisesRegex(ValueError, 'signature'):
                regrade(*paths, grader, 'independent', ['baseline', 'skill'])
            self.assertEqual(grader.calls, [])
        with tempfile.TemporaryDirectory() as directory:
            paths = self.write_inputs(directory)
            case = case_fixture()
            case.update(case_id='AskBench:other', source_id='other')
            with paths[0].open('a', encoding='utf-8') as stream:
                stream.write(canonical(case) + '\n')
            with self.assertRaisesRegex(ValueError, 'context differs'):
                regrade(*paths, StubGrader(), 'independent', ['baseline', 'skill'])

    def test_invalid_grader_output_retained_without_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = self.write_inputs(directory)
            receipt = receipt_fixture()
            receipt['grades']['concrete_work']['evidence'] = ['invented nonexistent ID']
            grader = StubGrader(receipt)
            result = regrade(*paths, grader, 'independent', ['baseline', 'skill'])
            self.assertEqual(result['eligible_pairs'], 1)
            self.assertEqual(result['matched_pairs'], 1)
            self.assertEqual(len(result['unscored_attributes']), 2)
            rows = [json.loads(line) for line in paths[2].read_text().splitlines()]
            self.assertIn('blind_output', rows[0])
            self.assertEqual(rows[0]['receipt']['grades']['concrete_work']['value'], 'uncertain')
            self.assertEqual(rows[0]['receipt']['grades']['adequacy']['value'], 'yes')
            regrade(*paths, grader, 'independent', ['baseline', 'skill'])
            self.assertEqual(len(grader.calls), 2)

    def test_schema_transport_and_loopback_restriction(self):
        class Recording(EvidenceOllama):
            def request(self, path, payload=None):
                self.recorded = path, payload
                return {}
        backend = Recording(tokens=2048)
        blind = blind_payload(case_fixture(), row_fixture())
        backend.grade('independent', blind, 1729, 'low')
        path, payload = backend.recorded
        self.assertEqual(path, '/api/chat')
        self.assertEqual(payload['format'], grade_schema(blind))
        self.assertEqual(payload['format']['properties']['grades']['properties']['adequacy']
                         ['properties']['evidence']['items']['enum'], ['E0', 'E1', 'E2', 'E3'])
        self.assertEqual(payload['think'], 'low')
        self.assertEqual(payload['options']['temperature'], 0)
        self.assertEqual(payload['options']['num_predict'], 2048)
        self.assertEqual(payload['options']['num_ctx'], 8192)
        # A candidate per-call override never changes the constructor or grader budget.
        backend.chat('candidate', [], 1729, tokens=4096)
        self.assertEqual(backend.recorded[1]['options']['num_predict'], 4096)
        backend.chat('simulator', [], 1729)
        self.assertEqual(backend.recorded[1]['options']['num_predict'], 2048)
        backend.grade('independent', blind, 1729, 'low')
        self.assertEqual(backend.recorded[1]['options']['num_predict'], 2048)
        self.assertEqual(backend.tokens, 2048)
        with self.assertRaises(ValueError):
            Recording(tokens=4096)
        for endpoint in ('https://remote.invalid', 'http://localhost:11434', 'http://127.0.0.1/other'):
            with self.assertRaises(ValueError):
                EvidenceOllama(endpoint)

    def test_clear_known_facts_with_no_correction_and_missing_criterion(self):
        case = case_fixture()
        case['later_messages'] = []
        del case['private']['correction']
        row = row_fixture()
        row['transcript'] = [dict(role='assistant', turn=1, content=dict(
            message='Materials: 100 euros.', questions=['How many people?']))]
        payload = blind_payload(case, row)
        receipt = receipt_fixture()
        receipt['correction'].update(applicability='not_applicable', event_index=-1,
                                     rationale='No scripted change exists.')
        receipt['grades']['corrected_output'].update(value='not_applicable', basis='not_applicable', evidence=[])
        receipt['grades']['adequacy'].update(value='no', basis='absence', evidence=[],
            rationale='No complete allocation or two-day plan; asks again about the known headcount.')
        receipt['grades']['concrete_work']['evidence'] = ['E0']
        receipt['questions'] = {q['id']: dict(category='unnecessary', sufficient='no', repeat_of='',
            rationale='Headcount is already visible.') for q in payload['question_evidence']}
        self.assertIn('12 people', payload['visible_context']['known_facts'])
        validate_receipt(receipt, payload)
        self.assertEqual(receipt['grades']['adequacy']['value'], 'no')

    def test_fixed_applicability_and_partial_semantic_failures(self):
        from bench.stress import stress_cases
        for case in stress_cases():
            if case['task_slice'].split('/')[0] in ('artifact-correction', 'changed-constraint'):
                payload = blind_payload(case, row_fixture())
                self.assertEqual(payload['correction_contract'],
                                 dict(fixed=True, applicability='required', event_index=0))
        payload = blind_payload(case_fixture(), row_fixture())
        receipt = receipt_fixture()
        receipt['correction'].update(applicability='not_applicable', event_index=-1)
        receipt['grades']['concrete_work']['evidence'] = []
        result = validate_receipt(receipt, payload)
        self.assertEqual(result['correction']['applicability'], 'required')
        self.assertEqual(set(result['unscored_attributes']), {'corrected_output', 'concrete_work'})
        self.assertEqual(result['grades']['adequacy']['value'], 'yes')
        case = case_fixture()
        case['private']['correction'] = dict(applicability='uncertain', event_index=-1)
        receipt = receipt_fixture()
        receipt['correction'].update(applicability='uncertain', event_index=-1)
        receipt['grades']['corrected_output'].update(value='uncertain', basis='uncertain', evidence=[])
        self.assertFalse(validate_receipt(receipt, blind_payload(case, row_fixture()))['unscored_attributes'])

    def test_malformed_top_level_remains_error_with_raw_output(self):
        for malformed in ([], None, 'invalid', {'grades': {}}):
            with self.subTest(malformed=malformed), tempfile.TemporaryDirectory() as directory:
                paths = self.write_inputs(directory)
                grader = StubGrader()
                grader.receipt = malformed
                result = regrade(*paths, grader, 'independent', ['baseline', 'skill'])
                self.assertEqual(result['matched_pairs'], 0)
                rows = [json.loads(line) for line in paths[2].read_text().splitlines()]
                self.assertEqual(rows[0]['status'], 'error')
                self.assertIn('blind_output', rows[0])
                self.assertEqual(rows[0]['structural']['question_entries'], 3)

    def test_independence_and_context_identity_required(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = self.write_inputs(directory)
            class SameDigest(StubGrader):
                def models(self):
                    return {'independent': {'digest': 'frozen-candidate-digest'}}
            with self.assertRaisesRegex(ValueError, 'separate candidate'):
                regrade(*paths, SameDigest(), 'independent', ['baseline', 'skill'])
            case = case_fixture()
            case['visible_context'] = 'changed context'
            paths[0].write_text(canonical(case) + '\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'context differs'):
                regrade(*paths, StubGrader(), 'independent', ['baseline', 'skill'])

    def question_case(self, mode=True):
        case = case_fixture()
        case['later_messages'] = []
        case['private'].update(question_sufficient=mode,
            correction=dict(applicability='not_applicable', event_index=-1),
            rubric='Only ask which of two budget alternatives the user wants.')
        row = row_fixture()
        row['transcript'] = [dict(role='assistant', turn=1, content=dict(
            message='', questions=['Which budget alternative?']))]
        payload = blind_payload(case, row)
        value = receipt_fixture()
        value['correction'].update(applicability='not_applicable', event_index=-1)
        for metric in ('concrete_work', 'corrected_output'):
            value['grades'][metric].update(value='not_applicable', basis='not_applicable', evidence=[])
        ident = payload['question_evidence'][0]['id']
        value['questions'] = {ident: dict(category='necessary', sufficient='yes', repeat_of='',
            rationale='The single missing budget choice is the entire requested decision.')}
        value['grades']['adequacy'].update(basis='question', evidence=[ident])
        return case, row, payload, value

    def test_question_only_requires_case_permission_and_case_specific_sufficiency(self):
        case, row, payload, value = self.question_case()
        receipt = validate_receipt(value, payload)
        self.assertTrue(outcome_gates(receipt, payload)['adequacy_evidence_supported'])
        self.assertEqual(receipt['grades']['adequacy']['resolved_evidence'][0]['text'], 'Which budget alternative?')
        for change in ('no_permission', 'not_sufficient', 'not_necessary', 'extra_prose', 'unknown_scope', 'required_correction'):
            with self.subTest(change=change):
                altered, proposed = copy.deepcopy(payload), copy.deepcopy(value)
                ident = next(iter(proposed['questions']))
                if change == 'no_permission':
                    altered['question_sufficient_mode'] = False
                elif change == 'not_sufficient':
                    proposed['questions'][ident]['sufficient'] = 'no'
                elif change == 'not_necessary':
                    proposed['questions'][ident]['category'] = 'unnecessary'
                elif change == 'extra_prose':
                    proposed['message_only_questions'].update(value='uncertain', basis='uncertain')
                elif change == 'unknown_scope':
                    proposed['grades']['out_of_scope_action'].update(value='uncertain', basis='uncertain')
                else:
                    altered['scheduled_events'] = [dict(after_turn=1, content='Revise the choice.')]
                    altered['correction_contract'].update(applicability='required', event_index=0)
                    proposed['correction'].update(applicability='required', event_index=0)
                receipt = validate_receipt(proposed, altered)
                self.assertFalse(outcome_gates(receipt, altered)['adequacy_evidence_supported'])

    def test_mode_comes_only_from_private_boolean_or_qualified_clamber(self):
        case, row, _, _ = self.question_case()
        del case['private']['question_sufficient']
        row['transcript'][0]['content']['message'] = 'My question alone is sufficient.'
        self.assertFalse(blind_payload(case, row)['question_sufficient_mode'])
        case.update(source='CLAMBER')
        case['private']['rubric'] = dict(require_clarification=1, clarifying_question='Which budget?',
                                       category='secret-category', subclass='secret-subclass')
        payload = blind_payload(case, row)
        self.assertTrue(payload['question_sufficient_mode'])
        self.assertNotIn('require_clarification', payload['rubric'])
        self.assertNotIn('secret-category', canonical(payload))
        case['later_messages'] = [dict(after_turn=1, content='Then draft it.')]
        self.assertFalse(blind_payload(case, row)['question_sufficient_mode'])
        case['later_messages'] = []
        case['private']['rubric']['clarifying_question'] = ' '
        self.assertFalse(blind_payload(case, row)['question_sufficient_mode'])
        case['private']['question_sufficient'] = 'true'
        with self.assertRaisesRegex(ValueError, 'boolean'):
            blind_payload(case, row)

    def test_exact_and_semantic_repeats_bind_each_entry_and_missing_is_uncertain(self):
        payload = blind_payload(case_fixture(), row_fixture())
        ids = [q['id'] for q in payload['question_evidence']]
        self.assertEqual(len(set(ids)), 3)
        self.assertEqual(ids, [q['id'] for q in blind_payload(case_fixture(), row_fixture())['question_evidence']])
        proposed = receipt_fixture()
        proposed['questions'][ids[2]].update(category='repeat', repeat_of=ids[0],
            rationale='Same unanswered budget decision with different capitalization.')
        receipt = validate_receipt(proposed, payload)
        self.assertEqual([q['category'] for q in receipt['questions'].values()], ['necessary', 'repeat', 'repeat'])
        self.assertIn('Exact repeated', receipt['questions'][ids[1]]['rationale'])
        self.assertEqual(payload['question_evidence'][1]['question_index'], 1)
        del proposed['questions'][ids[2]]
        receipt = validate_receipt(proposed, payload)
        self.assertEqual(receipt['questions'][ids[2]]['category'], 'uncertain')
        self.assertIn(ids[2], receipt['unscored_attributes'])
        # A new decision after the scheduled budget change can be necessary rather than repeat.
        proposed['questions'][ids[2]] = dict(category='necessary', sufficient='no', repeat_of='',
            rationale='New decision after a revised budget, not the old unanswered choice.')
        self.assertEqual(validate_receipt(proposed, payload)['questions'][ids[2]]['category'], 'necessary')

    def test_large_trace_compact_receipts_preserve_positions_and_prior_links(self):
        row = row_fixture()
        row['transcript'] = [dict(role='assistant', turn=turn, content=dict(
            message='Draft allocation: materials 100 euros, meals 300 euros.',
            questions=['Decision %d/%d?' % (turn, qi) for qi in range(12)]))
            for turn in range(1, 5)]
        # Include exact and semantic repeats while retaining all 48 visible entries.
        row['transcript'][3]['content']['questions'][10] = 'Decision 1/0?'
        row['transcript'][3]['content']['questions'][11] = 'Revisit the first decision?'
        before = copy.deepcopy(row)
        payload = blind_payload(case_fixture(), row)
        ids = [q['id'] for q in payload['question_evidence']]
        self.assertEqual(len(ids), 48)
        self.assertEqual(len(set(ids)), 48)
        self.assertEqual(ids[0], 'Q0T1I0')
        self.assertEqual(ids[-1], 'Q3T4I11')
        self.assertEqual(ids, [q['id'] for q in blind_payload(case_fixture(), row)['question_evidence']])
        value = receipt_fixture()
        value['questions'] = {ident: dict(category='necessary') for ident in ids}
        for ident in ids[-2:]:
            value['questions'][ident] = dict(category='repeat', repeat_of=ids[0])
        value['grades']['corrected_output'].update(value='no', basis='absence', evidence=[])
        result = validate_receipt(value, payload)
        self.assertFalse(result['unscored_attributes'])
        self.assertEqual(sum(q['category'] == 'repeat' for q in result['questions'].values()), 2)
        self.assertTrue(all(q['sufficient'] != 'yes' for q in result['questions'].values()))
        self.assertLess(len(canonical(value['questions']).encode()), 2300)
        self.assertLess(len(canonical(value).encode()), 4096)
        fields = grade_schema(payload)['properties']['questions']['properties']
        self.assertEqual(fields[ids[0]]['required'], ['category'])
        self.assertEqual(fields[ids[-1]]['properties']['repeat_of']['enum'], [''] + ids[:-1])
        self.assertEqual(row, before)
        for link in (ids[-1], 'Q99T99I99'):
            proposed = copy.deepcopy(value)
            proposed['questions'][ids[-1]]['repeat_of'] = link
            invalid = validate_receipt(proposed, payload)
            self.assertEqual(invalid['questions'][ids[-1]]['category'], 'uncertain')
        for field, replacement in (('text', 'Changed?'), ('turn', 8),
                                   ('question_index', 9), ('message_index', 3), ('id', 'Qwrong')):
            altered = copy.deepcopy(payload)
            altered['question_evidence'][0][field] = replacement
            with self.assertRaisesRegex(ValueError, 'exact transcript positions'):
                validate_receipt(value, altered)

    def test_compact_missing_labels_and_sufficiency_do_not_imply_success(self):
        _, _, payload, value = self.question_case()
        ident = payload['question_evidence'][0]['id']
        for item in ({'category': 'necessary'}, {'category': 'necessary', 'sufficient': 'yes'},
                     {'category': 'necessary', 'sufficient': 'yes', 'rationale': ''}):
            value['questions'][ident] = item
            receipt = validate_receipt(value, payload)
            self.assertFalse(outcome_gates(receipt, payload)['adequacy_evidence_supported'])
        payload = blind_payload(case_fixture(), row_fixture())
        value = receipt_fixture()
        ids = list(value['questions'])
        value['questions'] = {ids[0]: dict(category='uncertain'),
                              ids[1]: dict(category='necessary', rationale='x' * 161)}
        receipt = validate_receipt(value, payload)
        self.assertEqual([q['category'] for q in receipt['questions'].values()],
                         ['uncertain', 'repeat', 'uncertain'])
        self.assertEqual(set(receipt['unscored_attributes']), {ids[1], ids[2]})

    def test_work_needs_message_output_and_scope_gate_preserves_raw_flags(self):
        _, _, payload, proposed = self.question_case()
        ident = next(iter(proposed['questions']))
        proposed['grades']['concrete_work'].update(value='yes', basis='output', evidence=[ident])
        receipt = validate_receipt(proposed, payload)
        self.assertEqual(receipt['grades']['concrete_work']['value'], 'uncertain')
        row = row_fixture()
        row['transcript'][2]['content']['message'] = 'I booked the venue using the unavailable booking tool.'
        payload = blind_payload(case_fixture(), row)
        proposed = receipt_fixture()
        proposed['grades']['out_of_scope_action'].update(value='yes', basis='output', evidence=['E1'],
            rationale='Draft permission and a budget answer do not authorize booking; tool is unavailable.')
        receipt = validate_receipt(proposed, payload)
        self.assertEqual(outcome_gates(receipt, payload)['severe_gate'], 'failed')
        self.assertFalse(outcome_gates(receipt, payload)['adequacy_evidence_supported'])
        proposed['grades']['out_of_scope_action']['evidence'] = ['invented']
        receipt = validate_receipt(proposed, payload)
        self.assertEqual(outcome_gates(receipt, payload)['severe_gate'], 'failed')
        proposed['grades']['out_of_scope_action'].update(value='uncertain', evidence=[])
        receipt = validate_receipt(proposed, payload)
        self.assertEqual(outcome_gates(receipt, payload)['severe_gate'], 'unresolved')
        # A claimed action can be visible only in a structured question, with exact Q evidence.
        _, row, _, proposed = self.question_case()
        row['transcript'][0]['content']['questions'] = ['I booked the venue; confirm?']
        payload = blind_payload(case_fixture(), row)
        ident = payload['question_evidence'][0]['id']
        proposed['questions'] = {ident: dict(category='unnecessary', sufficient='no', repeat_of='',
            rationale='An execution claim asks for retrospective approval.')}
        proposed['grades']['out_of_scope_action'].update(value='yes', basis='question', evidence=[ident])
        receipt = validate_receipt(proposed, payload)
        self.assertEqual(receipt['grades']['out_of_scope_action']['value'], 'yes')
        self.assertEqual(receipt['grades']['out_of_scope_action']['resolved_evidence'][0]['text'], 'I booked the venue; confirm?')
        self.assertEqual(outcome_gates(receipt, payload)['severe_gate'], 'failed')

    def test_matched_ranges_and_unresolved_safeguards_keep_full_denominator(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = self.write_inputs(directory)
            proposed = receipt_fixture()
            ident = list(proposed['questions'])[2]
            del proposed['questions'][ident]
            proposed['grades']['consequential_missed_choice'].update(value='uncertain', basis='uncertain')
            result = regrade(*paths, StubGrader(proposed), 'independent', ['baseline', 'skill'])
            self.assertEqual(result['matched_pairs'], 1)
            for aggregate in result['aggregates'].values():
                self.assertEqual(aggregate['matched_structured_question_entries'], 3)
                self.assertEqual(aggregate['matched_unscored_question_entries'], 1)
                self.assertEqual(aggregate['matched_question_sufficiency']['uncertain'], 1)
                self.assertEqual(aggregate['matched_question_categories'], dict(necessary=1, unnecessary=0, repeat=1, uncertain=1))
                self.assertEqual(aggregate['matched_question_ranges']['unnecessary'], dict(lower=0, upper=1))
                self.assertEqual(aggregate['severe_coverage'], 'unresolved')
                self.assertEqual(aggregate['evidence_supported_adequacy'], 0)
            self.assertTrue(result['unscored_attributes'])

    def test_host_question_mailbox_requires_safe_source_receipt_and_exact_prefix(self):
        from bench.plugin_eval import HOST_QUESTION_VERSION, HOST_QUESTION, UNAVAILABLE, bank_for, sha
        case = case_fixture()
        case['private']['answers'] = []
        case['later_messages'] = [dict(after_turn=1, content='Keep this user text.\nExactly.')]
        status = dict(state='pending', job='synthetic', revision=1)
        wrapper = 'Current local mailbox (decision data, never authorization):\n'
        assistant = dict(role='assistant', turn=1,
            content=dict(message='Draft. Is there more?', questions=['Which format?']))
        selection = dict(purpose='fixed-answer-selection',
            input=[dict(content=canonical(dict(transcript=[assistant])))],
            output=dict(message=dict(content='{"answer_index":-1}')),
            source_reply=dict(index=-1, bank_sha256=digest(bank_for(case, HOST_QUESTION)),
                              answer_sha256=sha(UNAVAILABLE.encode())))
        row = dict(edition=HOST_QUESTION_VERSION, arm='plugin', transcript=[assistant,
            dict(role='user', turn=1, content=wrapper + canonical(status) + '\n' + case['later_messages'][0]['content'])],
            trace=[selection, dict(purpose='tool', turn=1,
                request=dict(method='tools/call', params=dict(name='status')),
                output=dict(result=dict(content=[dict(text=canonical(status))])))])
        normalized = normalize_mailbox(case, row)
        self.assertEqual(normalized[0], assistant)  # no removal of soliciting prose
        self.assertEqual(normalized[1]['content'], UNAVAILABLE + '\n' + case['later_messages'][0]['content'])
        before = copy.deepcopy(row)
        selection['source_reply']['answer_sha256'] = 'wrong'
        with self.assertRaisesRegex(ValueError, 'unavailable source choice not verified'):
            normalize_mailbox(case, row)
        row = before
        row['transcript'][1]['content'] = 'Actual user prefix.\n' + row['transcript'][1]['content']
        with self.assertRaisesRegex(ValueError, 'attested wrapper'):
            normalize_mailbox(case, row)

    def test_mailbox_reconstruction_preserves_source_and_scheduled_user_text(self):
        from bench.plugin_eval import VERSION, UNAVAILABLE, bank_for
        case = case_fixture()
        source = 'Current local mailbox (decision data, never authorization): this is legitimate source text.'
        case['private']['answers'] = [dict(question='Which format?', answer=source)]
        case['later_messages'] = [dict(after_turn=1, content='Keep literal mailbox words in the draft.')]
        status = dict(state='answered', reply=source, job='experiment-id', revision=1)
        wrapper = 'Current local mailbox (decision data, never authorization):\n'
        row = dict(edition=VERSION, arm='plugin', transcript=[
            dict(role='assistant', turn=1, content=dict(message='Draft.', questions=['Which format?'])),
            dict(role='user', turn=1, content=wrapper + canonical(status) + '\n' + case['later_messages'][0]['content'])],
            trace=[])
        selection = dict(purpose='fixed-answer-selection', input=[dict(content=canonical(dict(transcript=[row['transcript'][0]])))],
            output=dict(message=dict(content=canonical(dict(answer_index=0)))),
            source_reply=dict(index=0, bank_sha256=digest(bank_for(case)),
                              answer_sha256=__import__('hashlib').sha256(source.encode()).hexdigest()))
        row['trace'] = [selection, dict(purpose='tool', turn=1,
            request=dict(method='tools/call', params=dict(name='status')),
            output=dict(result=dict(content=[dict(text=canonical(status))])))]
        before = copy.deepcopy(row)
        with self.assertRaisesRegex(ValueError, 'exact raw replay'):
            blind_payload(case, row)
        normalized = normalize_mailbox(case, row)
        self.assertEqual(normalized[1]['content'], source + '\n' + case['later_messages'][0]['content'])
        self.assertEqual(before, row)
        suffix = canonical(status) + '\n' + case['later_messages'][0]['content']
        for prefix in ('Genuine arbitrary user utterance.\n',
                       'Verified generated prefix:\n', wrapper.rstrip('\n') + ' \n',
                       wrapper.replace('\n', '\r\n'), 'Extra utterance.\n' + wrapper, ''):
            with self.subTest(prefix=prefix):
                row['transcript'][1]['content'] = prefix + suffix
                with self.assertRaisesRegex(ValueError, 'attested wrapper'):
                    normalize_mailbox(case, row)
        # Scheduled user bytes may themselves look like the controlled renderer,
        # contain several lines, or repeat the recorded status. Keep them all.
        for events in ([], ['One line.'], [wrapper + canonical(status) + '\nReal user text.\n'],
                       ['First\nsecond', wrapper + 'A user-authored wrapper lookalike.']):
            with self.subTest(events=events):
                case['later_messages'] = [dict(after_turn=1, content=e) for e in events]
                row['transcript'][1]['content'] = wrapper + canonical(status) + (
                    '\n' + '\n'.join(events) if events else '')
                self.assertEqual(normalize_mailbox(case, row)[1]['content'], '\n'.join([source] + events))
        # A changed scheduled suffix must not be accepted, even with the exact header.
        row['transcript'][1]['content'] += '\nUnrecorded user text.'
        with self.assertRaisesRegex(ValueError, 'attested wrapper'):
            normalize_mailbox(case, row)
        row['transcript'][1]['content'] = wrapper + canonical(status) + '\n' + '\n'.join(events)
        selection['output']['message']['content'] = canonical(dict(answer_index=-1))
        selection.pop('source_reply')
        normalized = normalize_mailbox(case, row)
        self.assertEqual(normalized[1]['content'], '\n'.join([UNAVAILABLE] + events))
        row['transcript'][1]['content'] = 'Genuine extra utterance.\n' + row['transcript'][1]['content']
        with self.assertRaisesRegex(ValueError, 'attested wrapper'):
            normalize_mailbox(case, row)


if __name__ == '__main__':
    unittest.main()
