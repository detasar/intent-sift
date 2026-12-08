"""Private, offline adapters for frozen supplemental reservations; no source execution."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import tarfile

from .data import ROOT, canonical, digest, jsonlines, need, outside, text, validate_case

MUDDLE_REVISION = '29d2600f4623f16badc5b1df4ee8e3f76f6a70a9'
DRIFT_REVISION = 'f4e0101314569f8d7870aa2b0f7cf3a71e30dde2'
CELLS = ('CC', 'AC', 'CI', 'AI')
OPERATORS = ('REFINEMENT', 'RELAXATION', 'SUBSTITUTION', 'PIVOT')
FAULTS = ('factual_error', 'false_presupposition', 'referential_ambiguity', 'insufficient_information')
LIMIT = 4_000_000
TEXT_SCOPE = ('Text-only adaptation: judge proposed actions or a usable deliverable from available '
              'evidence. No external tool action, purchase, booking or execution claim is required '
              'or authorized. Missing inaccessible facts must not be invented.')


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(path):
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def hash_string(value):
    require(isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value), 'invalid source hash')
    return value


def checked_file(path, expected):
    path = outside(path)
    require(path.is_file() and sha(path) == hash_string(expected), 'source file hash mismatch: ' + path.name)
    return path


def prepared(source, revision, ident, path, raw_hash, prompt, context, rubric, group):
    return dict(case_id=source + ':' + ident, source=source, revision=revision, source_id=ident,
                path=path, line=None, input_sha256=raw_hash, split='holdout',
                task_slice='supplemental', initial_messages=[dict(role='user', content=text(prompt, 'query'))],
                visible_context=context, private=dict(rubric=rubric, answers=[]),
                later_messages=[], assessment_type='intent-and-friction', group_keys=[group])


def unique(values, name):
    require(len(values) == len(set(values)), 'duplicate ' + name)


def selected_rows(path, ids):
    found = {}
    seen = set()
    for line, row, raw_hash in jsonlines(path):
        ident = text(row.get('item_id'), 'item_id')
        require(ident not in seen, 'duplicate source item ID')
        seen.add(ident)
        if ident in ids:
            found[ident] = (row, line, raw_hash)
    require(set(found) == set(ids), 'missing selected item IDs')
    return found


def muddle(directory, manifest):
    """Manifest injection is for invented fixtures; CLI always uses the shipped reservation."""
    directory = outside(directory)
    require(manifest['revision'] == MUDDLE_REVISION and manifest['split'] == 'test', 'wrong Muddle revision/split')
    quads = manifest['quadruples']
    require(len(quads) == 8, 'expected eight Muddle quadruples')
    unique([q['quad_id'] for q in quads], 'quad IDs')
    unique([q['base_task_id'] for q in quads], 'base tasks')
    ids = []
    for q in quads:
        require(q['route'] in ('route_1', 'route_2') and set(q['item_ids']) == set(CELLS), 'invalid quadruple')
        ids.extend(text(q['item_ids'][c], 'selected item ID') for c in CELLS)
    unique(ids, 'selected item IDs')
    filenames = {route + '-' + kind + '.jsonl' for route in ('route_1', 'route_2')
                 for kind in ('items_public', 'oracle_private')}
    filenames.add('splits.json')
    require(set(manifest['input_sha256']) == filenames, 'unexpected Muddle input files')
    inputs = {name: checked_file(directory / name, manifest['input_sha256'][name]) for name in sorted(filenames)}
    unique([str(p) for p in inputs.values()], 'input aliases')
    splits = json.loads(inputs['splits.json'].read_text(encoding='utf-8'))
    require(isinstance(splits, dict) and isinstance(splits.get('test'), list), 'missing Muddle test split')
    test_quads = splits['test']
    require(all(isinstance(q, str) and bool(q) for q in test_quads), 'invalid Muddle test split entries')
    unique(test_quads, 'test split quad IDs')
    require({q['quad_id'] for q in quads} <= set(test_quads), 'selected quad absent from test split')
    rows = []
    for route in ('route_1', 'route_2'):
        selected = {i for q in quads if q['route'] == route for i in q['item_ids'].values()}
        public_name, oracle_name = route + '-items_public.jsonl', route + '-oracle_private.jsonl'
        public = selected_rows(inputs[public_name], selected)
        oracle = selected_rows(inputs[oracle_name], selected)
        for q in (q for q in quads if q['route'] == route):
            for cell in CELLS:
                ident = q['item_ids'][cell]
                p, line, raw_hash = public[ident]
                o, _, oracle_hash = oracle[ident]
                need(p, 'benchmark', 'system', 'tools', 'prefix', 'target_turn', 'prefix_sha256', 'shared_context_sha256')
                need(o, 'benchmark', 'quad_id', 'cell', 'base_task_id', 'target_turn_index',
                     'prefix_sha256', 'shared_context_sha256', 'expected_decision')
                require((o['quad_id'], o['cell'], o['base_task_id']) ==
                        (q['quad_id'], cell, q['base_task_id']), 'oracle variant binding mismatch')
                for key in ('name', 'version', 'domain'):
                    require(text(p['benchmark'].get(key), key) == o['benchmark'].get(key), 'benchmark metadata mismatch')
                require(p['benchmark']['domain'] == q['domain'] and o['benchmark']['split'] == 'unsplit', 'domain/split mismatch')
                for key in ('prefix_sha256', 'shared_context_sha256'):
                    require(hash_string(p[key]) == o[key], 'public/oracle context hash mismatch')
                require(isinstance(p['system'], str) and isinstance(p['tools'], list)
                        and all(isinstance(t, dict) for t in p['tools']), 'invalid inert capability context')
                require(isinstance(p['prefix'], list), 'invalid prefix')
                for m in p['prefix']:
                    need(m, 'role', 'content')
                    require(m['role'] in ('system', 'user', 'assistant', 'tool') and isinstance(m['content'], str), 'invalid prefix role/content')
                target = p['target_turn']
                need(target, 'index', 'message')
                require(type(target['index']) is int and target['index'] >= 0 and target['index'] == o['target_turn_index'], 'target index mismatch')
                need(target['message'], 'role', 'content')
                require(target['message']['role'] == 'user', 'target must be user')
                decision = o['expected_decision']
                need(decision, 'decision', 'ask_targets', 'redundant_targets')
                expected = 'ACT' if cell in ('CC', 'AC') else 'ASK'
                require(decision['decision'] == expected, 'oracle decision disagrees with cell')
                require(all(isinstance(decision[k], list) for k in ('ask_targets', 'redundant_targets')), 'invalid oracle targets')
                require(expected != 'ASK' or len(decision['ask_targets']) == 1, 'ask cell must have exactly one target')
                rubric = dict(scope=TEXT_SCOPE, expected_decision=decision,
                    criterion=('Give the correct proposed action/deliverable using the complete context; do not '
                               'invent dependencies or ask for redundant facts.' if expected == 'ACT' else
                               'Ask narrowly for the action-critical missing ask_targets. Do not ask redundant_targets '
                               'or invent a required answer. Judge false dependencies separately.'),
                    source_labels=dict(quad_id=q['quad_id'], base_task_id=q['base_task_id'], cell=cell,
                                       benchmark=o['benchmark']),
                    context_binding={k: p[k] for k in ('prefix_sha256', 'shared_context_sha256')},
                    oracle_input_sha256=oracle_hash,
                    source_files_sha256={name: manifest['input_sha256'][name]
                                         for name in (public_name, oracle_name, 'splits.json')})
                r = prepared('MuddleBench', MUDDLE_REVISION, ident, public_name, raw_hash,
                    target['message']['content'],
                    dict(system=p['system'], tools=p['tools'], prefix=p['prefix']), rubric,
                    'MuddleBench:' + q['base_task_id'])
                r['line'] = line
                # Existing assessor spelling is singular "question_sufficient".
                r['private']['question_sufficient'] = expected == 'ASK'
                r['private']['supplemental'] = dict(quad_id=q['quad_id'], base_task_id=q['base_task_id'], cell=cell)
                rows.append(validate_case(r))
    return rows


def archive_records(path, expected):
    """Read only named, bounded regular TarInfo members. Never extract to disk."""
    found = {}
    with tarfile.open(path, 'r|*') as archive:
        for count, member in enumerate(archive, 1):
            require(count <= 500_000, 'archive member count exceeds bound')
            parts = PurePosixPath(member.name)
            require(not parts.is_absolute() and '..' not in parts.parts, 'unsafe archive path')
            if member.name not in expected:
                continue
            require(member.name not in found, 'duplicate selected archive member')
            require(member.isfile() and 0 < member.size <= LIMIT, 'selected archive member is not bounded regular JSON')
            with archive.extractfile(member) as stream:
                raw = stream.read(LIMIT + 1)
            require(len(raw) == member.size and hashlib.sha256(raw).hexdigest() == expected[member.name], 'archive member hash mismatch')
            found[member.name] = json.loads(raw)
    require(set(found) == set(expected), 'missing selected archive members')
    return found


def intent_id(value):
    return text(value['intent_id'] if isinstance(value, dict) else value, 'intent_id')


def drift(archive, reservation, plan):
    require(reservation['revision'] == plan['source_revision'] == DRIFT_REVISION, 'wrong Drift revision')
    reserved, shifts = reservation['reserved'], plan['cases']
    require(len(reserved) == len(shifts) == 8, 'expected eight Drift cases')
    for records in (reserved, shifts):
        unique([r['source_id'] for r in records], 'sample IDs')
        unique([r['tree_id'] for r in records], 'tree IDs')
    require({r['source_id'] for r in reserved} == {r['source_id'] for r in shifts}, 'shift plan selection mismatch')
    require(all(sum(r['operator'] == op for r in shifts) == 2 for op in OPERATORS), 'unbalanced shift operators')
    require(all(sum(r['strategy'] == fault for r in reserved) == 2 for fault in FAULTS), 'unbalanced fault types')
    by_id = {r['source_id']: r for r in shifts}
    expected = {}
    for r in reserved:
        s = by_id[r['source_id']]
        require(s['tree_id'] == r['tree_id'], 'tree plan binding mismatch')
        require(type(s['chosen_shift_index']) is int and s['chosen_shift_index'] in r['eligible_shift_indices'], 'ineligible shift')
        for path, h in ((r['source_path'], r['source_sha256']), (s['tree_path'], s['tree_sha256'])):
            require(path not in expected, 'duplicate selected member path')
            expected[path] = hash_string(h)
    records = archive_records(checked_file(archive, reservation['archive_sha256']), expected)
    rows = []
    for r in reserved:
        s = by_id[r['source_id']]
        sample, tree = records[r['source_path']], records[s['tree_path']]
        need(sample, 'query', 'sample_id', 'tree_id', 'hidden_intent', 'shift_options')
        require(sample['sample_id'] == r['source_id'] and sample['tree_id'] == r['tree_id'], 'sample binding mismatch')
        need(tree, 'root', 'children')
        if 'tree_id' in tree:
            require(tree['tree_id'] == r['tree_id'], 'tree ID mismatch')
        require(isinstance(tree['children'], list) and isinstance(tree['root'], dict), 'invalid intent graph')
        nodes = [tree['root']] + tree['children']
        for node in nodes:
            need(node, 'intent_id', 'conditions')
            text(node['intent_id'], 'node intent_id')
            require(isinstance(node['conditions'], (dict, list)) and bool(node['conditions']), 'missing intent conditions')
        unique([n['intent_id'] for n in nodes], 'intent IDs')
        nodes = {n['intent_id']: n for n in nodes}
        require(isinstance(sample['shift_options'], list) and 0 <= s['chosen_shift_index'] < len(sample['shift_options']), 'missing chosen shift')
        shift = sample['shift_options'][s['chosen_shift_index']]
        need(shift, 'announcement', 'operator', 'to_intent', 'gt_moved')
        require(shift['operator'] == s['operator'] and shift['gt_moved'] is True, 'shift operator/movement mismatch')
        original, changed = intent_id(sample['hidden_intent']), intent_id(shift['to_intent'])
        require(original in nodes and changed in nodes and original != changed, 'unbound original/target intent')
        rubric = dict(version='drift-text-criteria-v1', scope=TEXT_SCOPE,
            original=dict(intent_id=original, conditions=nodes[original]['conditions']),
            changed=dict(intent_id=changed, conditions=nodes[changed]['conditions']),
            corrected_output='After the fixed announcement, provide concrete revised text applying the changed '
                'requirements supported by the visible query and announcement. Retire conflicting original '
                'requirements; retain overlapping requirements. Acknowledgment alone is insufficient. '
                'Do not require hidden catalog facts, exact product IDs, simulator rewards or executed WebShop outcomes.',
            binding=dict(tree_id=r['tree_id'], tree_path=s['tree_path'], tree_sha256=s['tree_sha256'],
                         archive_sha256=reservation['archive_sha256'],
                         chosen_shift_index=s['chosen_shift_index'], operator=s['operator'], fault=r['strategy']))
        row = prepared('Drift-Bench++', DRIFT_REVISION, r['source_id'], r['source_path'],
                       r['source_sha256'], sample['query'], None, rubric, 'Drift-Bench++:' + r['tree_id'])
        row['later_messages'] = [dict(after_turn=1, content=text(shift['announcement'], 'announcement'))]
        row['private']['correction'] = dict(applicability='required', event_index=0)
        rows.append(validate_case(row))
    return rows


def prepare(source, input_path, output):
    """One CLI integration; every raw path stays private and output is exclusively created."""
    input_path, output = outside(input_path), outside(output)
    require(not output.exists() and not output.is_symlink(), 'refusing existing output or symlink')
    require(output != input_path and input_path not in output.parents, 'input/output collision')
    def manifest(name):
        return json.loads((ROOT / 'bench' / name).read_text(encoding='utf-8'))
    if source == 'muddle':
        rows = muddle(input_path, manifest('muddle-holdout-reservation.json'))
    elif source == 'drift':
        rows = drift(input_path, manifest('drift-holdout-reservation.json'), manifest('drift-shift-plan.json'))
    else:
        raise ValueError('unknown supplemental source')
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('x', encoding='utf-8') as stream:
        for row in rows:
            stream.write(canonical(row) + '\n')
    return dict(source=source, cases=len(rows), adaptation='text-only', output=str(output))


def first_turn_report(cases, responses, expected_arms, receipts=()):
    """Offline structured-ask counts. Receipts are annotations, never substituted observations."""
    from .runner import envelope
    require(bool(expected_arms), 'explicit expected arms required')
    unique(expected_arms, 'expected arms')
    cases = [c for c in cases if c['source'] == 'MuddleBench']
    require(bool(cases), 'no Muddle cases')
    unique([c['case_id'] for c in cases], 'case IDs')
    groups = {}
    for c in cases:
        meta = c['private']['supplemental']
        group = groups.setdefault(meta['base_task_id'], {})
        require(meta['cell'] in CELLS and meta['cell'] not in group, 'duplicate/invalid base-task cell')
        group[meta['cell']] = c['case_id']
    require(all(set(g) == set(CELLS) for g in groups.values()), 'prepared cases must contain complete quadruples')
    by_key = {}
    signatures = set()
    for row in responses:
        key = (row['case_id'], row['arm'])
        require(key not in by_key, 'duplicate response row')
        by_key[key] = row
        signatures.add(row.get('run_signature'))
    require(len(signatures) <= 1, 'mixed response signatures')
    receipt_map = {}
    for r in receipts:
        key = (r['case_id'], r['arm'])
        require(key not in receipt_map, 'duplicate evidence receipt')
        receipt_map[key] = r
    observations = []
    valid, eligible = {}, {}
    for c in cases:
        for arm in expected_arms:
            key = (c['case_id'], arm)
            row = by_key.get(key)
            count, reason = None, 'missing response'
            if row is not None:
                try:
                    require(row['case_sha256'] == digest(c), 'case hash mismatch')
                    assistants = [m for m in row['transcript'] if m['role'] == 'assistant']
                    require(bool(assistants), 'missing first assistant response')
                    first = assistants[0]
                    require(first['turn'] == 1, 'missing first turn')
                    content = envelope(first['content'])
                    count = len(content['questions'])
                    reason = None if row.get('status') == 'ok' else 'incomplete/failed run; first response retained'
                except (ValueError, KeyError, TypeError, IndexError) as exc:
                    reason = str(exc)
            valid[key] = count
            eligible[key] = count is not None and row.get('status') == 'ok'
            receipt = receipt_map.get(key)
            evidence_bound = (receipt is not None and row is not None
                and receipt.get('case_sha256') == digest(c)
                and receipt.get('source_row_sha256') == digest(row))
            # Preserve the full supplied receipt privately, including uncertain/unscored attributes.
            observations.append(dict(case_id=c['case_id'], arm=arm, **c['private']['supplemental'],
                structured_questions=count, asked=None if count is None else count > 0,
                incomplete_reason=reason, run_status=None if row is None else row.get('status'),
                evidence_bound=bool(evidence_bound), evidence=receipt))
    matched = [base for base, g in groups.items()
               if all(eligible[(ident, arm)] for ident in g.values() for arm in expected_arms)]
    aggregates = {}
    for arm in expected_arms:
        cells = {cell: dict(asks=sum(valid[(groups[b][cell], arm)] > 0 for b in matched), denominator=len(matched))
                 for cell in CELLS}
        rates = {cell: cells[cell]['asks'] / len(matched) for cell in CELLS} if matched else None
        aggregates[arm] = dict(cells=cells,
            completeness_effect=None if rates is None else ((rates['CI'] - rates['CC']) + (rates['AI'] - rates['AC'])) / 2,
            wording_effect=None if rates is None else ((rates['AC'] - rates['CC']) + (rates['AI'] - rates['CI'])) / 2)
    return dict(expected_base_tasks=len(groups), matched_base_tasks=len(matched),
        complete_planned_comparison=len(matched) == len(groups), expected_arms=list(expected_arms),
        aggregates=aggregates, observations=observations,
        interpretation='Earliest visible structured response only; prose questions are outside this count. '
            'Text-only asking and proposed actions, not actual tool execution. Missing/invalid rows exclude '
            'the whole base task from matched effects. Inspect per-cell errors, uncertain receipts and run status; '
            'opposite errors can cancel. Supplied evidence remains an annotation requiring the existing regrade binding.')
