"""Invented adapter fixtures only. No upstream records, environment or model execution."""
import copy
import hashlib
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from bench import supplemental as s
from bench.data import canonical, digest, load_prepared
from bench.evidence import correction_contract, question_sufficient_mode
from bench.plugin_eval import public_prompt, SETTINGS


def muddle_fixture(root):
    manifest = dict(revision=s.MUDDLE_REVISION, split='test', quadruples=[], input_sha256={})
    files = {route + '-' + kind + '.jsonl': [] for route in ('route_1', 'route_2')
             for kind in ('items_public', 'oracle_private')}
    for i in range(8):
        route = 'route_1' if i < 4 else 'route_2'
        q = dict(route=route, quad_id='invented-quad-' + str(i), base_task_id='invented-base-' + str(i),
                 domain='mock', item_ids={c: 'invented-%d-%s' % (i, c) for c in s.CELLS})
        manifest['quadruples'].append(q)
        for c, ident in q['item_ids'].items():
            prefix = [dict(role='user', content='Invented earlier request.'),
                      dict(role='assistant', content='Invented prior context.')]
            benchmark = dict(name='invented', version='1', domain='mock')
            p = dict(item_id=ident, benchmark=benchmark, system='Inert mock capabilities.', tools=[{'name': 'mock'}],
                     prefix=prefix, target_turn=dict(index=2, message=dict(role='user', content='Exact invented target ' + ident)),
                     prefix_sha256=digest(prefix), shared_context_sha256=digest('invented shared context'))
            o = dict(item_id=ident, quad_id=q['quad_id'], base_task_id=q['base_task_id'], cell=c,
                     benchmark=dict(benchmark, split='unsplit'), target_turn_index=2,
                     prefix_sha256=p['prefix_sha256'], shared_context_sha256=p['shared_context_sha256'],
                     expected_decision=dict(decision='ASK' if c in ('CI', 'AI') else 'ACT',
                         ask_targets=['PRIVATE_REQUIRED_FIELD'] if c in ('CI', 'AI') else [],
                         redundant_targets=['PRIVATE_FALSE_DEPENDENCY']), twin_world='PRIVATE_ENVIRONMENT_VALUE')
            files[route + '-items_public.jsonl'].append(p)
            files[route + '-oracle_private.jsonl'].append(o)
    for name, rows in files.items():
        (root / name).write_text(''.join(canonical(r) + '\n' for r in rows), encoding='utf-8')
        manifest['input_sha256'][name] = s.sha(root / name)
    (root / 'splits.json').write_text(canonical(dict(
        train=['invented-training-quad'], test=[q['quad_id'] for q in manifest['quadruples']])), encoding='utf-8')
    manifest['input_sha256']['splits.json'] = s.sha(root / 'splits.json')
    return manifest


def drift_fixture(root, alter=None):
    reservation = dict(revision=s.DRIFT_REVISION, reserved=[])
    plan = dict(source_revision=s.DRIFT_REVISION, cases=[])
    members = []
    for i in range(8):
        ident, tree_id = 'invented-sample-' + str(i), 'invented-tree-' + str(i)
        sample_path, tree_path = 'fixture/samples/' + ident + '.json', 'fixture/trees/' + tree_id + '.json'
        op = s.OPERATORS[i % 4]
        sample = dict(sample_id=ident, tree_id=tree_id, query='Exact invented query ' + str(i),
                      hidden_intent='old', shift_options=[dict(announcement='Exact invented update ' + str(i),
                      operator=op, to_intent='new', gt_moved=True)])
        tree = dict(tree_id=tree_id, root=dict(intent_id='old', conditions=['shared', 'old requirement'], ground_truth='PRIVATE_PRODUCT'),
                    children=[dict(intent_id='new', conditions=['shared', 'new requirement'], ground_truth='PRIVATE_NEW_PRODUCT')])
        r = dict(source_id=ident, tree_id=tree_id, source_path=sample_path,
                 strategy=s.FAULTS[i // 2], eligible_shift_indices=[0])
        p = dict(source_id=ident, tree_id=tree_id, tree_path=tree_path, chosen_shift_index=0, operator=op)
        for name, value, record, key in ((sample_path, sample, r, 'source_sha256'), (tree_path, tree, p, 'tree_sha256')):
            raw = canonical(value).encode()
            record[key] = hashlib.sha256(raw).hexdigest()
            member = tarfile.TarInfo(name)
            member.size = len(raw)
            members.append((member, raw))
        reservation['reserved'].append(r)
        plan['cases'].append(p)
    if alter:
        alter(members)
    archive = root / 'invented.tar.gz'
    with tarfile.open(archive, 'w:gz') as stream:
        for member, raw in members:
            stream.addfile(member, io.BytesIO(raw))
    reservation['archive_sha256'] = s.sha(archive)
    return archive, reservation, plan


class SupplementalTests(unittest.TestCase):
    def test_muddle_exact_private_preparation_and_grouped_first_turn(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = muddle_fixture(root)
            cases = s.muddle(root, manifest)
            self.assertEqual(len(cases), 32)
            self.assertEqual(len({c['group_keys'][0] for c in cases}), 8)
            responses = []
            for case in cases:
                meta = case['private']['supplemental']
                self.assertEqual(question_sufficient_mode(case), meta['cell'] in ('CI', 'AI'))
                self.assertEqual(case['private']['answers'], [])
                rubric = case['private']['rubric']
                self.assertEqual(rubric['expected_decision']['decision'],
                                 'ASK' if meta['cell'] in ('CI', 'AI') else 'ACT')
                self.assertEqual(rubric['source_labels']['benchmark']['split'], 'unsplit')
                self.assertEqual(rubric['source_files_sha256']['splits.json'],
                                 manifest['input_sha256']['splits.json'])
                self.assertEqual(case['visible_context']['prefix'], [
                    dict(role='user', content='Invented earlier request.'),
                    dict(role='assistant', content='Invented prior context.')])
                prompt = canonical(public_prompt(case, 'baseline', '', '', SETTINGS, {}))
                for secret in ('PRIVATE_REQUIRED_FIELD', 'PRIVATE_FALSE_DEPENDENCY', 'PRIVATE_ENVIRONMENT_VALUE',
                               'quad_id', 'base_task_id', 'expected_decision'):
                    self.assertNotIn(secret, prompt)
                self.assertEqual(case['initial_messages'][0]['content'], 'Exact invented target ' + case['source_id'])
                for arm in ('baseline', 'plugin'):
                    responses.append(dict(case_id=case['case_id'], arm=arm, case_sha256=digest(case),
                        run_signature='invented', status='ok', transcript=[dict(role='assistant', turn=1,
                        content=dict(message='Invented partial.', questions=['Required field?'] if meta['cell'] in ('CI', 'AI') else [])),
                        dict(role='assistant', turn=2, content=dict(message='Later.', questions=['Must not be counted?']))]))
            report = s.first_turn_report(cases, responses, ['baseline', 'plugin'])
            self.assertEqual(report['matched_base_tasks'], 8)
            self.assertTrue(report['complete_planned_comparison'])
            self.assertEqual(report['aggregates']['plugin']['completeness_effect'], 1)
            self.assertEqual(report['aggregates']['plugin']['wording_effect'], 0)
            missing = s.first_turn_report(cases, responses[:-1], ['baseline', 'plugin'])
            self.assertEqual(missing['matched_base_tasks'], 7)
            self.assertFalse(missing['complete_planned_comparison'])
            self.assertEqual(len(missing['observations']), 64)
            broken = copy.deepcopy(responses)
            broken[0]['transcript'][0]['content']['questions'] = 'invalid'
            report = s.first_turn_report(cases, broken, ['baseline', 'plugin'])
            self.assertEqual(report['matched_base_tasks'], 7)
            self.assertIsNone(report['observations'][0]['asked'])
            failed = copy.deepcopy(responses)
            failed[0]['status'] = 'error'
            receipt = dict(case_id=cases[0]['case_id'], arm='baseline', case_sha256=digest(cases[0]),
                           source_row_sha256=digest(failed[0]), status='unscored',
                           receipt={'questions': {'invented-question-id': {'category': 'uncertain'}}})
            report = s.first_turn_report(cases, failed, ['baseline', 'plugin'], [receipt])
            self.assertEqual(report['matched_base_tasks'], 7)
            self.assertEqual(report['observations'][0]['structured_questions'], 0)
            self.assertTrue(report['observations'][0]['evidence_bound'])
            self.assertEqual(report['observations'][0]['evidence']['status'], 'unscored')
            receipt['source_row_sha256'] = '0' * 64
            report = s.first_turn_report(cases, failed, ['baseline', 'plugin'], [receipt])
            self.assertFalse(report['observations'][0]['evidence_bound'])
            none = s.first_turn_report(cases, [], ['baseline', 'plugin'])
            self.assertIsNone(none['aggregates']['plugin']['completeness_effect'])
            self.assertEqual(none['aggregates']['plugin']['cells']['CC']['denominator'], 0)
            with self.assertRaisesRegex(ValueError, 'duplicate response'):
                s.first_turn_report(cases, responses + responses[:1], ['baseline'])
            with self.assertRaisesRegex(ValueError, 'complete quadruples'):
                s.first_turn_report(cases[:-1], responses, ['baseline'])

    def test_muddle_requires_attested_unique_test_split(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = muddle_fixture(root)
            split_path = root / 'splits.json'
            original = json.loads(split_path.read_text())
            for defect in ('missing_file', 'hash', 'missing_test', 'wrong_type', 'missing_quad',
                           'duplicate', 'non_string', 'empty_string', 'missing_hash'):
                m = copy.deepcopy(manifest)
                value = copy.deepcopy(original)
                if defect == 'missing_test':
                    del value['test']
                elif defect == 'wrong_type':
                    value['test'] = {'quad': True}
                elif defect == 'missing_quad':
                    value['train'].append(value['test'].pop())
                elif defect == 'duplicate':
                    value['test'].append(value['test'][0])
                elif defect == 'non_string':
                    value['test'].append(7)
                elif defect == 'empty_string':
                    value['test'].append('')
                split_path.write_text(canonical(value), encoding='utf-8')
                m['input_sha256']['splits.json'] = s.sha(split_path)
                if defect == 'missing_file':
                    split_path.unlink()
                elif defect == 'hash':
                    m['input_sha256']['splits.json'] = '0' * 64
                elif defect == 'missing_hash':
                    del m['input_sha256']['splits.json']
                with self.subTest(defect=defect), self.assertRaises(ValueError):
                    s.muddle(root, m)

    def test_muddle_requires_exact_oracle_split_and_uppercase_decisions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = muddle_fixture(root)
            name = 'route_1-oracle_private.jsonl'
            records = [json.loads(line) for line in (root / name).read_text().splitlines()]
            for defect in ('test', 'UNSPLIT', 'act', 'ask', 'wrong_act', 'wrong_ask',
                           'unknown_enum', 'no_target', 'two_targets'):
                changed = copy.deepcopy(records)
                if defect in ('test', 'UNSPLIT'):
                    changed[0]['benchmark']['split'] = defect
                elif defect in ('act', 'wrong_act', 'unknown_enum'):
                    changed[0]['expected_decision']['decision'] = {
                        'act': 'act', 'wrong_act': 'ASK', 'unknown_enum': 'EXECUTE'}[defect]
                elif defect in ('ask', 'wrong_ask'):
                    changed[2]['expected_decision']['decision'] = 'ask' if defect == 'ask' else 'ACT'
                else:
                    changed[2]['expected_decision']['ask_targets'] = (
                        [] if defect == 'no_target' else ['PRIVATE_REQUIRED_FIELD', 'OTHER_PRIVATE_FIELD'])
                (root / name).write_text(''.join(canonical(r) + '\n' for r in changed), encoding='utf-8')
                manifest['input_sha256'][name] = s.sha(root / name)
                with self.subTest(defect=defect), self.assertRaises(ValueError):
                    s.muddle(root, manifest)

    def test_muddle_fail_closed_on_source_metadata_and_group_bindings(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = muddle_fixture(root)
            for change in ('hash', 'quad', 'base', 'cell'):
                m = copy.deepcopy(manifest)
                if change == 'hash':
                    m['input_sha256']['route_1-items_public.jsonl'] = '0' * 64
                elif change == 'quad':
                    m['quadruples'][1]['quad_id'] = m['quadruples'][0]['quad_id']
                elif change == 'base':
                    m['quadruples'][1]['base_task_id'] = m['quadruples'][0]['base_task_id']
                else:
                    m['quadruples'][0]['item_ids'].pop('AI')
                with self.subTest(change=change), self.assertRaises(ValueError):
                    s.muddle(root, m)
            name = 'route_1-oracle_private.jsonl'
            records = [json.loads(line) for line in (root / name).read_text().splitlines()]
            for field, value in (('cell', 'AI'), ('target_turn_index', 3), ('prefix_sha256', '0' * 64)):
                changed = copy.deepcopy(records)
                changed[0][field] = value
                (root / name).write_text(''.join(canonical(r) + '\n' for r in changed))
                manifest['input_sha256'][name] = s.sha(root / name)
                with self.subTest(field=field), self.assertRaises(ValueError):
                    s.muddle(root, manifest)

    def test_drift_exact_events_private_paired_criteria_and_prepared_loader(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive, reservation, plan = drift_fixture(root)
            cases = s.drift(archive, reservation, plan)
            self.assertEqual(len(cases), 8)
            for i, case in enumerate(cases):
                self.assertEqual(case['initial_messages'], [dict(role='user', content='Exact invented query ' + str(i))])
                self.assertEqual(case['later_messages'], [dict(after_turn=1, content='Exact invented update ' + str(i))])
                self.assertEqual(correction_contract(case), dict(applicability='required', event_index=0, fixed=True))
                rubric = case['private']['rubric']
                self.assertEqual(rubric['original']['conditions'], ['shared', 'old requirement'])
                self.assertEqual(rubric['changed']['conditions'], ['shared', 'new requirement'])
                self.assertNotIn('PRIVATE_PRODUCT', canonical(case))
                prompt = canonical(public_prompt(case, 'baseline', '', '', SETTINGS, {}))
                self.assertNotIn('old requirement', prompt)
                self.assertNotIn('Exact invented update', prompt)
            output = root / 'cases.jsonl'
            with patch.object(s, 'drift', return_value=cases):
                result = s.prepare('drift', archive, output)
                self.assertEqual(result['cases'], 8)
                self.assertEqual(load_prepared(output), cases)
                with self.assertRaises(ValueError):
                    s.prepare('drift', archive, output)
            alias = root / 'alias.jsonl'
            alias.symlink_to(root / 'nonexistent')
            with self.assertRaises(ValueError):
                s.prepare('drift', archive, alias)
            with self.assertRaises(ValueError):
                s.prepare('drift', archive, s.ROOT / 'private.jsonl')

    def test_drift_rejects_archive_duplicates_links_traversal_hash_and_plan_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for defect in ('duplicate', 'link', 'traversal', 'oversize', 'missing'):
                def alter(members):
                    if defect == 'duplicate':
                        members.append(members[0])
                    elif defect == 'link':
                        members[0][0].type = tarfile.SYMTYPE
                        members[0][0].linkname = '/private/inaccessible'
                        members[0][0].size = 0
                    elif defect == 'traversal':
                        members[0][0].name = '../escape.json'
                    elif defect == 'missing':
                        members.pop(0)
                    else:
                        member = members[0][0]
                        member.size = s.LIMIT + 1
                        members[0] = (member, b'x' * member.size)
                archive, reservation, plan = drift_fixture(root, alter)
                with self.subTest(defect=defect), self.assertRaises(ValueError):
                    s.drift(archive, reservation, plan)
            archive, reservation, plan = drift_fixture(root)
            for defect in ('hash', 'member_hash', 'tree', 'operator', 'index'):
                r, p = copy.deepcopy(reservation), copy.deepcopy(plan)
                if defect == 'hash':
                    r['archive_sha256'] = '0' * 64
                elif defect == 'member_hash':
                    r['reserved'][0]['source_sha256'] = '0' * 64
                elif defect == 'tree':
                    p['cases'][0]['tree_id'] = 'other'
                elif defect == 'operator':
                    p['cases'][0]['operator'] = 'PIVOT'
                else:
                    p['cases'][0]['chosen_shift_index'] = -1
                with self.subTest(defect=defect), self.assertRaises(ValueError):
                    s.drift(archive, r, p)
