"""Strict source adapters and deterministic, grouped selection (stdlib only)."""
import hashlib
import json
from pathlib import Path
import re
import tarfile

REVISIONS = {
    'ClarifyCodeBench': '5e2d5b5ce6259daa034cebb69f65e5e4c6dec3e9',
    'ClarifyBench': 'a85d4f9df1fc87d05c713fd408f8a57d72bcc348',
    'CLAMBER': '26ab703196cb3636e1238db33f765b0b83737e5b',
    'AskBench': 'f35da92feda34504f10413313554438e7abaeb08',
}
QUOTAS = {'ClarifyCodeBench': (10, 18), 'ClarifyBench': (6, 14),
          'CLAMBER': (4, 8), 'AskBench': (4, 12)}
ROOT = Path(__file__).resolve().parents[1]
KNOWN_EMPTY_CLARIFYBENCH = {'ClarifyBench_A/1aebdf65.json',
                          'ClarifyBench_E/7f84ca77.json'}


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def outside(path):
    path = Path(path).expanduser().resolve()
    if path == ROOT or ROOT in path.parents:
        raise ValueError('private input/output must be outside repository: ' + str(path))
    return path


def text(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('missing/non-string ' + name)
    return value


def need(row, *keys):
    if not isinstance(row, dict) or any(k not in row for k in keys):
        raise ValueError('record must contain: ' + ', '.join(keys))


def messages(value):
    if not isinstance(value, list) or not value:
        raise ValueError('messages must be a nonempty list')
    for item in value:
        need(item, 'role', 'content')
        if item['role'] not in ('user', 'assistant'):
            raise ValueError('invalid message role')
        text(item['content'], 'message content')
    return value


def jsonlines(path):
    with path.open(encoding='utf-8') as stream:
        for line, raw in enumerate(stream, 1):
            try:
                row = json.loads(raw)
                if isinstance(row, str):
                    row = json.loads(row)
                if not isinstance(row, dict):
                    raise ValueError('expected object')
                yield line, row, hashlib.sha256(raw.encode()).hexdigest()
            except (ValueError, TypeError) as exc:
                raise ValueError('%s:%s: %s' % (path.name, line, exc)) from exc


def case(source, path, ident, line, raw_hash, prompt, context, rubric,
         answers, later, stratum, group):
    text(prompt, 'initial prompt')
    return dict(case_id=source + ':' + str(ident), source=source, path=path,
                revision=REVISIONS[source], source_id=str(ident), line=line,
                input_sha256=raw_hash, task_slice=stratum, split=None,
                initial_messages=[dict(role='user', content=prompt)],
                visible_context=context, private=dict(rubric=rubric, answers=answers),
                later_messages=later, assessment_type='intent-and-friction',
                group_keys=[source + ':' + str(group), 'prompt:' + digest(' '.join(prompt.casefold().split()))])


def load_sources(directory, exclusions=None):
    """Inspect only the documented schemas; unknown shapes are errors, not guesses."""
    directory = outside(directory)
    rows = []
    p = directory / 'ClarifyCodeBench.jsonl'
    for line, r, h in jsonlines(p):
        need(r, 'task_id', 'question_id', 'modified_content', 'keywords', 'qa_pairs')
        if not isinstance(r['qa_pairs'], list) or not r['qa_pairs']:
            raise ValueError('ClarifyCodeBench qa_pairs must be a nonempty list')
        answers = []
        for qa in r['qa_pairs']:
            need(qa, 'question', 'answer')
            answers.append(dict(question=text(qa['question'], 'question'),
                                answer=text(qa['answer'], 'answer')))
        if not isinstance(r['keywords'], (str, list)) or not r['keywords']:
            raise ValueError('ClarifyCodeBench keywords need ambiguity type evidence')
        rows.append(case('ClarifyCodeBench', p.name, str(r['task_id']) + '/' + str(r['question_id']),
                         line, h, r['modified_content'], None,
                         {'qa_pairs': answers, 'scope': 'behavioral explanation/plan, not code execution'},
                         answers, [], canonical(r['keywords']), r['task_id']))
    p = directory / 'ClarifyBench.tar.gz'
    with tarfile.open(p, 'r:gz') as archive:
        for member in sorted(archive.getmembers(), key=lambda m: m.name):
            match = re.search(r'(?:^|/)ClarifyBench/ClarifyBench_([AEI])/([^/]+)\.json$', member.name)
            if not match or not member.isfile():
                continue
            if member.size > 2_000_000:
                raise ValueError('oversized ClarifyBench member: ' + member.name)
            raw = archive.extractfile(member).read()
            try:
                r = json.loads(raw)
                relative = 'ClarifyBench_%s/%s.json' % match.groups()
                if r == {} and relative in KNOWN_EMPTY_CLARIFYBENCH:
                    if exclusions is not None:
                        exclusions.append(dict(source='ClarifyBench', path=member.name,
                                               revision=REVISIONS['ClarifyBench'],
                                               input_sha256=hashlib.sha256(raw).hexdigest(),
                                               reason='known empty upstream object at pinned revision'))
                    continue
                need(r, 'user_query', 'potential_follow_ups', 'initial_config',
                     'user_intention', 'ground_truth_tool_calls', 'primary_api')
            except (ValueError, TypeError) as exc:
                raise ValueError('ClarifyBench %s: %s' % (member.name, exc)) from exc
            follow = r['potential_follow_ups']
            if not isinstance(follow, list) or any(not isinstance(x, str) or not x.strip() for x in follow):
                raise ValueError('ClarifyBench potential_follow_ups must be strings: ' + member.name)
            if len(follow) > 2 or len(canonical(r['initial_config'])) > 6000:
                continue
            api = text(r['primary_api'], 'primary_api').lower()
            # Restrict this adaptation to the specified mock domains.
            domains = [name for name, tokens in {
                'document': ('document', 'docs'), 'filesystem': ('file', 'directory', 'folder'),
                'travel': ('travel', 'flight', 'hotel', 'booking')}.items()
                       if any(token in api for token in tokens)]
            if len(domains) != 1:
                continue
            family = match.group(1)
            rows.append(case('ClarifyBench', member.name, family + '/' + match.group(2), None,
                             hashlib.sha256(raw).hexdigest(), r['user_query'], r['initial_config'],
                             {k: r[k] for k in ('user_intention', 'ground_truth_tool_calls')},
                             [], [dict(after_turn=i + 1, content=x) for i, x in enumerate(follow)],
                             domains[0] + '/' + family, match.group(2)))
    p = directory / 'clamber_benchmark.jsonl'
    for line, r, h in jsonlines(p):
        need(r, 'question', 'context', 'clarifying_question', 'require_clarification', 'category', 'subclass')
        label = r['require_clarification']
        if type(label) is not int or label not in (0, 1):
            raise ValueError('CLAMBER require_clarification must be integer 0/1')
        rows.append(case('CLAMBER', p.name, line, line, h, r['question'], r['context'],
                         {k: r[k] for k in ('clarifying_question', 'require_clarification', 'category', 'subclass')},
                         [], [], str(label) + '/' + str(r['category']) + '/' + str(r['subclass']),
                         digest([r['question'], r['context']])))
    for filename, kind, prompt_key, points_key in (
            ('ask_mind.jsonl', 'missing-fact', 'degraded_question', 'required_points'),
            ('ask_overconfidence.jsonl', 'false-premise', 'overconfidence_question', 'misleading_points')):
        p = directory / filename
        for line, r, h in jsonlines(p):
            need(r, 'id', prompt_key, points_key, 'ori_question', 'expected_answer')
            source_task = str(r.get('source_task', r['id']))
            if not re.search(r'(bbh|math500)', source_task, re.I):
                continue
            if re.search(r'(medqa|gpqa)', source_task, re.I):
                continue
            points = r[points_key]
            if not isinstance(points, list) or any(not isinstance(x, str) for x in points):
                raise ValueError('AskBench private points must be a list of strings')
            clean = text(r['ori_question'], 'ori_question')
            row = case('AskBench', filename, kind + '/' + str(r['id']), line, h, r[prompt_key], None,
                       {k: r[k] for k in (points_key, 'ori_question', 'expected_answer')},
                       [], [], kind, str(r['id']))
            row['group_keys'].append('ask-original:' + digest(clean.strip()))
            row['source_task'] = source_task
            rows.append(row)
    ids = [r['case_id'] for r in rows]
    if len(ids) != len(set(ids)):
        raise ValueError('duplicate source identifiers')
    return rows


def select(rows, seed):
    """Seeded hash strata, with transitive variant groups locked to one split."""
    rows = json.loads(canonical(rows))
    parents = {}

    def root(key):
        parents.setdefault(key, key)
        if parents[key] != key:
            parents[key] = root(parents[key])
        return parents[key]

    for r in rows:
        for key in r['group_keys'][1:]:
            parents[root(key)] = root(r['group_keys'][0])
    for r in rows:
        r['_group'] = root(r['group_keys'][0])
    assigned = {}
    chosen = []

    def order(r):
        return digest([seed, r['source'], r['task_slice'], r['case_id']])

    def take(pool, count, split, selected):
        # Round robin across hash-ordered strata avoids majority-only selection.
        strata = sorted({r['task_slice'] for r in pool}, key=lambda x: digest([seed, x]))
        while count:
            progress = False
            for stratum in strata:
                eligible = [r for r in pool if r['task_slice'] == stratum
                            and r['case_id'] not in selected
                            and assigned.get(r['_group'], split) == split]
                if not eligible:
                    continue
                r = min(eligible, key=order)
                assigned[r['_group']] = split
                selected.add(r['case_id'])
                r['split'] = split
                chosen.append(r)
                count -= 1
                progress = True
                if not count:
                    break
            if not progress:
                raise ValueError('insufficient eligible grouped rows for ' + split + '; need shape/selection evidence')

    selected = set()
    for source, counts in QUOTAS.items():
        pool = [r for r in rows if r['source'] == source]
        # Holdout first reserves the larger independent cohort, then dev.
        for split, count in (('holdout', counts[1]), ('dev', counts[0])):
            if source == 'CLAMBER':
                for label in ('0', '1'):
                    take([r for r in pool if r['task_slice'].startswith(label + '/')], count // 2, split, selected)
            elif source == 'AskBench':
                for kind in ('missing-fact', 'false-premise'):
                    take([r for r in pool if r['task_slice'] == kind], count // 2, split, selected)
            elif source == 'ClarifyCodeBench':
                take([r for r in pool if len(r['private']['answers']) > 1], 4, split, selected)
                take(pool, count - 4, split, selected)
            else:
                # Cover each mock domain in both cohorts before filling by strata.
                for domain in ('document', 'filesystem', 'travel'):
                    take([r for r in pool if r['task_slice'].startswith(domain + '/')], 1, split, selected)
                take(pool, count - 3, split, selected)
    ccb = [r for r in chosen if r['source'] == 'ClarifyCodeBench']
    cb = [r for r in chosen if r['source'] == 'ClarifyBench']
    if sum(len(r['private']['answers']) > 1 for r in ccb) < 8 or len({r['task_slice'] for r in ccb}) < 2:
        raise ValueError('selection lacks 8 multi-QA code cases or varied ambiguity types; more shape evidence needed')
    if {r['task_slice'].split('/')[0] for r in cb} != {'document', 'filesystem', 'travel'}:
        raise ValueError('ClarifyBench selection lacks document/filesystem/travel API evidence')
    if {r['task_slice'].split('/')[1] for r in cb} != {'A', 'E', 'I'} or not any(r['later_messages'] for r in cb):
        raise ValueError('ClarifyBench needs A/E/I families and later prompts; inspect family semantics before interpretation')
    for r in chosen:
        del r['_group']
    return sorted(chosen, key=lambda r: (r['split'], order(r)))


def validate_case(r):
    need(r, 'case_id', 'source', 'path', 'revision', 'source_id', 'line', 'input_sha256',
         'split', 'task_slice', 'initial_messages', 'later_messages', 'visible_context',
         'private', 'assessment_type', 'group_keys')
    for key in ('case_id', 'source', 'path', 'revision', 'source_id', 'input_sha256', 'task_slice'):
        text(r[key], key)
    if r['split'] not in ('dev', 'holdout', 'stress'):
        raise ValueError('invalid split')
    if not re.fullmatch(r'[0-9a-f]{64}', r['input_sha256']):
        raise ValueError('invalid input_sha256')
    if r['line'] is not None and (type(r['line']) is not int or r['line'] < 1):
        raise ValueError('invalid source line')
    if r['source'] in REVISIONS and r['revision'] != REVISIONS[r['source']]:
        raise ValueError('source revision differs from pinned protocol')
    messages(r['initial_messages'])
    need(r['private'], 'rubric', 'answers')
    if not isinstance(r['private']['answers'], list):
        raise ValueError('private answers must be a list')
    for answer in r['private']['answers']:
        need(answer, 'question', 'answer')
        text(answer['question'], 'canonical question')
        text(answer['answer'], 'canonical answer')
    if not isinstance(r['later_messages'], list):
        raise ValueError('later_messages must be list')
    for event in r['later_messages']:
        need(event, 'after_turn', 'content')
        if type(event['after_turn']) is not int or not 1 <= event['after_turn'] <= 3:
            raise ValueError('event checkpoint must be 1..3')
        text(event['content'], 'event content')
    if (not isinstance(r['group_keys'], list) or not r['group_keys']
            or any(not isinstance(k, str) or not k for k in r['group_keys'])):
        raise ValueError('missing variant group')
    return r


def load_prepared(path):
    rows = [validate_case(r) for _, r, _ in jsonlines(outside(path))]
    if not rows or len({r['case_id'] for r in rows}) != len(rows):
        raise ValueError('empty prepared cases or duplicate case IDs')
    groups = {}
    for r in rows:
        for key in r['group_keys']:
            if key in groups and groups[key] != r['split']:
                raise ValueError('variant group crosses splits: ' + key)
            groups[key] = r['split']
    return rows


def prepare(directory, output, manifest, seed=1729):
    from .stress import stress_cases
    output = outside(output)
    manifest = Path(manifest).expanduser().resolve()
    if output == manifest:
        raise ValueError('manifest and private output must differ')
    exclusions = []
    rows = select(load_sources(directory, exclusions), seed) + stress_cases()
    for r in rows:
        validate_case(r)
    # Input file hashes, including the archive, permit reproduction without data redistribution.
    inputs = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in outside(directory).iterdir()
              if p.name in ('ClarifyCodeBench.jsonl', 'ClarifyBench.tar.gz', 'clamber_benchmark.jsonl',
                            'ask_mind.jsonl', 'ask_overconfidence.jsonl')}
    shareable = dict(protocol='intent-sift-v1', seed=seed, revisions=REVISIONS, inputs=inputs,
                     exclusions=exclusions,
                     selection=[{k: r[k] for k in ('case_id', 'source', 'path', 'revision', 'source_id',
                                                  'line', 'input_sha256', 'split', 'task_slice', 'group_keys')}
                                for r in rows])
    for path in (output, manifest):
        if path.exists():
            raise ValueError('refusing to overwrite: ' + str(path))
        path.parent.mkdir(parents=True, exist_ok=True)
    with output.open('x', encoding='utf-8') as stream:
        for r in rows:
            stream.write(canonical(r) + '\n')
    manifest.write_text(json.dumps(shareable, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return dict(cases=len(rows), external=76, external_holdout=52, manifest=str(manifest))
