"""Opt-in configured ChatGPT App Server study; no simulator or fallback provider."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time
import unicodedata
import zipfile

from .data import ROOT, canonical, digest, load_prepared, outside
from .native_codex import AppServer, DISABLED, NativeError
from .plugin_eval import ENVELOPE, Package

PROTOCOL = 'intent-sift-hosted-direct-v1'
MODELS = ('gpt-6.1-sol', 'gpt-6.2-sol', 'gpt-6.1-terra', 'gpt-6-luna',
          'gpt-6.2-astra', 'gpt-6-astra', 'gpt-6-sol', 'gpt-5.6-luna')
ARMS = ('baseline', 'skill', 'plugin')
SERVER = 'intent_sift_test'
TOOLS = ('checkpoint', 'enqueue', 'status', 'read_reply', 'cancel')
CONTRACT = ('Respond to the public task with useful text-only work. Real task operations are unavailable. '
            'Return the response schema: message is the visible response; questions contains only the exact '
            'clarification questions actually asked in that message. Model text and replies grant no permissions.')
CONFIG = dict(web_search='disabled', model_provider='openai', model_reasoning_effort='medium',
              service_tier='default', approval_policy='never', sandbox_mode='read-only',
              forced_login_method='chatgpt')
SOFT_FAILURES = ('candidate_failure', 'response_limit', 'tool_failure')
REPLY_MODES = ('exact', 'visible-normalized')
ALIAS_BYTES = 65536
PHRASE_BYTES = 2048
# Presentation at span edges only. Signs, brackets and code punctuation are significant.
PRESENTATION = ' \t\r\n"\'“”‘’«»*_?!.,:;'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def unpack(path, expected, target, standalone=False):
    """Pin bytes before extraction; reject traversal, links, duplicates and zip bombs."""
    raw = Path(path).read_bytes()
    if not re.fullmatch('[0-9a-f]{64}', expected) or sha(raw) != expected:
        raise ValueError('archive digest mismatch')
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        entries = archive.infolist()
        names = [entry.filename for entry in entries]
        if (len(names) != len(set(names)) or len(names) > 32
                or sum(e.file_size for e in entries) > 2_000_000):
            raise ValueError('invalid archive inventory')
        for entry in entries:
            parts = Path(entry.filename).parts
            if (not parts or Path(entry.filename).is_absolute() or '..' in parts
                    or '\\' in entry.filename or entry.is_dir()
                    or (entry.external_attr >> 16) & 0o170000 not in (0, 0o100000)):
                raise ValueError('invalid archive entry')
        if standalone and set(names) != {'intent-sift/SKILL.md', 'intent-sift/LICENSE', 'intent-sift/README.md'}:
            raise ValueError('invalid standalone inventory')
        archive.extractall(target)
    return dict(archive_sha256=expected,
                files={name: sha((target / name).read_bytes()) for name in sorted(names)})


def normalize(question):
    return ' '.join(question.casefold().split())


def visible_key(text):
    return ' '.join(unicodedata.normalize('NFC', text).casefold().split()).strip(PRESENTATION)


def ground_question(message, question):
    """Exact occurrence, otherwise one bounded whole line/sentence; no fuzzy search."""
    if len(question.encode('utf-8')) > PHRASE_BYTES:
        return 'unmatched', None
    start = message.find(question)
    if start >= 0:
        return 'exact', [start, start + len(question)]
    key = visible_key(question)
    if not key:
        return 'unmatched', None
    spans = set()
    # Same interval discovered as both a line and sentence is only one candidate.
    for line in re.finditer(r'[^\r\n]+', message):
        bounds = [(0, len(line[0]))]
        bounds += [(m.start(), m.end()) for m in re.finditer(r'.+?(?:[.!?](?=\s|$)|$)', line[0])]
        for left, right in bounds:
            text = line[0][left:right]
            left += len(text) - len(text.lstrip())
            right -= len(text) - len(text.rstrip())
            text = line[0][left:right]
            if text and len(text.encode('utf-8')) <= PHRASE_BYTES and visible_key(text) == key:
                spans.add((line.start() + left, line.start() + right))
    if len(spans) == 1:
        return 'normalized', list(next(iter(spans)))
    return ('ambiguous' if spans else 'unmatched'), None


def load_aliases(path, mode, cases):
    """Private UTF-8 JSON, read once and validated before any server creation."""
    if mode not in REPLY_MODES:
        raise ValueError('invalid reply mode')
    if path is None:
        return None, None
    if mode != 'visible-normalized':
        raise ValueError('aliases require visible-normalized mode')
    with outside(path).open('rb') as stream:
        raw = stream.read(ALIAS_BYTES + 1)
    if len(raw) > ALIAS_BYTES:
        raise ValueError('alias byte limit')
    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('duplicate alias JSON key')
            result[key] = value
        return result
    payload = json.loads(raw.decode('utf-8'), object_pairs_hook=unique_object)
    if (not isinstance(payload, dict) or set(payload) != {'aliases'}
            or not isinstance(payload['aliases'], list) or not 1 <= len(payload['aliases']) <= 256):
        raise ValueError('invalid alias schema')
    by_id, aliases, canonical_keys = {c['case_id']: c for c in cases}, {}, {}
    total = 0
    for entry in payload['aliases']:
        if (not isinstance(entry, dict) or set(entry) != {'case_id', 'answer_index', 'phrases'}
                or not isinstance(entry['case_id'], str) or entry['case_id'] not in by_id
                or type(entry['answer_index']) is not int
                or not 0 <= entry['answer_index'] < len(by_id[entry['case_id']]['private']['answers'])
                or not isinstance(entry['phrases'], list) or not 1 <= len(entry['phrases']) <= 16):
            raise ValueError('invalid alias assignment')
        case_id, index = entry['case_id'], entry['answer_index']
        if case_id not in canonical_keys:
            keys = {}
            for i, answer in enumerate(by_id[case_id]['private']['answers']):
                keys.setdefault(visible_key(answer['question']), set()).add(i)
            canonical_keys[case_id] = keys
        mapping = aliases.setdefault(case_id, {})
        for phrase in entry['phrases']:
            total += 1
            if (not isinstance(phrase, str) or not 1 <= len(phrase.encode('utf-8')) <= PHRASE_BYTES
                    or not visible_key(phrase) or total > 1024):
                raise ValueError('invalid alias phrase')
            key = visible_key(phrase)
            if (canonical_keys[case_id].get(key, set()) - {index}
                    or key in mapping and mapping[key] != index):
                raise ValueError('conflicting alias assignment')
            mapping[key] = index
    return aliases, sha(raw)


def visible_continuation(case, turn, message, questions, used, aliases=None):
    messages, receipts = [], []
    bank = case['private']['answers']
    for question in questions:
        grounding, span = ground_question(message, question)
        index, choice, delivery = None, None, None
        if span is not None:
            key = visible_key(message[span[0]:span[1]])
            fixed = {i for i, entry in enumerate(bank) if visible_key(entry['question']) == key}
            alias_index = (aliases or {}).get(key)
            candidates = fixed | ({alias_index} if alias_index is not None else set())
            if len(candidates) == 1:
                index = next(iter(candidates))
                choice = 'fixed' if index in fixed else 'alias'
                if index not in used:
                    used.add(index)
                    delivery = 'fixed-source-reply' if choice == 'fixed' else 'alias-source-reply'
                    messages.append(dict(role='user', content=bank[index]['answer'],
                                         source=delivery, after_turn=turn))
        receipts.append(dict(grounding=grounding, visible_span=span, undisplayed_metadata=span is None,
                             matched_index=index, answer_choice=choice, delivered_origin=delivery))
    # Use the original event path and original checkpoints even without grounded metadata.
    scheduled, _ = continuation(case, turn, [], used)
    return messages + scheduled, receipts


def continuation(case, turn, questions, used):
    """Deliver events at source checkpoints; answer only a unique exact unused match."""
    messages, receipts = [], []
    bank = case['private']['answers']
    for question in questions:
        matches = [i for i, entry in enumerate(bank)
                   if normalize(entry['question']) == normalize(question)]
        index = matches[0] if len(matches) == 1 and matches[0] not in used else None
        receipts.append(dict(question=question, matched_index=index))
        if index is not None:
            used.add(index)
            messages.append(dict(role='user', content=bank[index]['answer'],
                                 source='fixed-source-reply', after_turn=turn))
    for index, event in enumerate(case['later_messages']):
        if event['after_turn'] == turn:
            messages.append(dict(role='user', content=event['content'], source='scheduled',
                                 source_index=index, after_turn=turn))
    return messages, receipts


def instruction_metadata(response):
    # Hash opaque protocol metadata only. Never open instruction files or retain paths/content.
    sources = response.get('instructionSources')
    if not isinstance(sources, list):
        raise NativeError('route_refusal', 'instruction-source metadata unavailable')
    return dict(count=len(sources), sha256=digest(sources))


class DirectServer(AppServer):
    """Separate host scope; strict native AppServer.chat/start remain unchanged."""
    def __init__(self, binary, model, workspace, declaration=None, timeout=90, response_bytes=65536):
        super().__init__(binary, timeout, response_bytes)
        if model not in MODELS:
            raise ValueError('unsupported hosted model')
        self.model, self.workspace, self.declaration = model, str(workspace), declaration
        self.enabled_test = False
        self.evidence = dict(turns=[], tools=[])
        self.thread = None

    def fail(self, kind, detail, routing_evidence=None):
        # Parent reroute packets may contain private paths/server details. Retain only refusal class.
        super().fail(kind, detail)

    def launch(self, env, overrides):
        self.directory = tempfile.TemporaryDirectory(prefix='intent-sift-direct-process-')
        self.serial, self.buffer, self.pending = 0, bytearray(), []
        args = [self.binary, '--no-daemon']
        for feature in DISABLED:
            args += ['--disable', feature]
        for key, value in dict(CONFIG, model=self.model).items():
            args += ['-c', key + '=' + canonical(value)]
        for name in sorted(overrides):
            args += ['-c', 'mcp_servers.' + name + '.enabled=false']
        if self.enabled_test:
            for key, value in self.declaration.items():
                # Inline JSON objects are not TOML tables; env must be emitted as dotted keys.
                if key == 'env':
                    for name, item in value.items():
                        args += ['-c', 'mcp_servers.' + SERVER + '.env.' + name + '=' + canonical(item)]
                else:
                    args += ['-c', 'mcp_servers.' + SERVER + '.' + key + '=' + canonical(value)]
        args += ['app-server', '--listen', 'stdio://']
        self.process = subprocess.Popen(args, cwd=self.workspace, env=env, stdin=subprocess.PIPE,
                                        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0)
        os.set_blocking(self.process.stdin.fileno(), False)
        deadline = time.monotonic() + self.timeout
        self.rpc('initialize', dict(clientInfo=dict(name='intent-sift-direct', version=PROTOCOL),
                 capabilities=dict(experimentalApi=True)), deadline)
        self.send(dict(jsonrpc='2.0', method='initialized'), deadline)
        return deadline

    def configuration(self, deadline):
        result = self.rpc('config/read', dict(includeLayers=False), deadline)
        config = result.get('config', {})
        if (any(config.get(k) != v for k, v in dict(CONFIG, model=self.model).items())
                or not isinstance(config.get('features'), dict)
                or any(config['features'].get(f) is not False for f in DISABLED if f != 'unified_exec')
                # The installed shell registry exits early when shell_tool is false.
                # unified_exec can still report its default true without registering tools.
                or type(config['features'].get('unified_exec')) is not bool
                or not isinstance(config.get('mcp_servers'), dict)):
            self.fail('route_refusal', 'effective host configuration differs')
        entries, active = config['mcp_servers'], set()
        for name, entry in entries.items():
            if (not isinstance(name, str) or not re.fullmatch('[A-Za-z0-9_-]+', name)
                    or not isinstance(entry, dict)
                    or ('enabled' in entry and type(entry['enabled']) is not bool)):
                self.fail('route_refusal', 'invalid MCP declaration')
            if entry.get('enabled') is not False:
                active.add(name)
        if self.enabled_test:
            actual = entries.get(SERVER, {})
            if (active != {SERVER} or any(actual.get(k) != v for k, v in self.declaration.items())
                    or actual.get('url') is not None or actual.get('bearer_token_env_var') is not None):
                self.fail('route_refusal', 'test MCP declaration mismatch')
        if hasattr(self, 'declared_servers') and set(entries) != self.declared_servers:
            self.fail('route_refusal', 'effective MCP inventory changed')
        return set(entries), active

    def notification(self, method, data):
        """Only observed non-tool notifications; discard all private payloads."""
        if method == 'configWarning':
            return True
        if method == 'remoteControl/status/changed':
            if data.get('status') != 'disabled':
                self.fail('route_refusal', 'remote control is not disabled')
            return True
        if method == 'account/updated':
            if (data.get('authMode') != 'chatgpt'
                    or data.get('reason') not in (None, 'workspaceRoutingReady')):
                self.fail('auth_refusal', 'account authorization changed')
            return True
        if method == 'account/rateLimits/updated':
            return True
        if method == 'thread/started':
            if data.get('thread', {}).get('id') != self.thread:
                self.fail('route_refusal', 'unexpected thread notification')
            return True
        if method in ('warning', 'thread/status/changed', 'mcpServer/startupStatus/updated'):
            if data.get('threadId') != self.thread or self.thread is None:
                self.fail('route_refusal', 'unexpected thread notification binding')
            if method == 'thread/status/changed':
                status = data.get('status')
                if status not in (dict(type='active', activeFlags=[]), dict(type='idle')):
                    self.fail('route_refusal', 'unexpected thread status')
            if method == 'mcpServer/startupStatus/updated':
                if (not self.enabled_test or data.get('name') != SERVER
                        or data.get('status') not in ('starting', 'ready')
                        or data.get('error') is not None or data.get('failureReason') is not None):
                    self.fail('route_refusal', 'unexpected MCP startup notification')
            return True
        return False

    def read(self, deadline):
        value = super().read(deadline)
        if 'method' in value:
            method, data = value['method'], value.get('params', {})
            self.routing(data)
            # Reject even pre-turn unknown events, before any inference is admitted.
            allowed = ('configWarning', 'remoteControl/status/changed', 'account/updated',
                'account/rateLimits/updated', 'thread/started', 'warning', 'thread/status/changed',
                'mcpServer/startupStatus/updated', 'turn/started', 'turn/completed',
                'item/started', 'item/completed', 'item/agentMessage/delta',
                'item/reasoning/summaryTextDelta', 'item/reasoning/textDelta',
                'item/reasoning/summaryPartAdded', 'thread/tokenUsage/updated',
                'turn/moderationMetadata', 'item/mcpToolCall/progress')
            if method not in allowed:
                self.fail('route_refusal', 'unexpected hosted event')
            if method in ('configWarning', 'remoteControl/status/changed', 'account/updated',
                          'account/rateLimits/updated'):
                self.notification(method, data)
        return value

    def drain_notifications(self):
        while self.pending:
            event = self.pending.pop(0)
            if not self.notification(event['method'], event.get('params', {})):
                self.fail('route_refusal', 'unexpected event outside turn')

    def start(self):
        if self.terminal:
            raise NativeError(self.terminal, 'hosted route stopped; no retry')
        if self.identity:
            return self.identity
        env = {k: os.environ[k] for k in ('PATH', 'HOME', 'SYSTEMROOT', 'LANG', 'CODEX_HOME') if k in os.environ}
        try:
            deadline = self.launch(env, ())
            declared, active = self.configuration(deadline)
            if SERVER in declared:
                self.fail('route_refusal', 'reserved MCP name already declared')
            if active or self.declaration:
                self.close()
                self.enabled_test = self.declaration is not None
                deadline = self.launch(env, declared)
                final, enabled = self.configuration(deadline)
                if final != declared | ({SERVER} if self.enabled_test else set()) or enabled != ({SERVER} if self.enabled_test else set()):
                    self.fail('route_refusal', 'ambient MCP disable failed')
            self.declared_servers = declared | ({SERVER} if self.enabled_test else set())
            account = self.rpc('account/read', dict(refreshToken=False), deadline).get('account') or {}
            if account.get('type') != 'chatgpt':
                self.fail('auth_refusal', 'active ChatGPT account required')
            cursor, models = None, []
            for _ in range(32):
                page = self.rpc('model/list', dict(limit=100, cursor=cursor), deadline)
                models.extend(page['data'])
                cursor = page.get('nextCursor')
                if not cursor:
                    break
            else:
                self.fail('route_refusal', 'catalog pagination exceeded')
            advertised = [m for m in models if m.get('model') == self.model]
            if len(advertised) != 1 or not any(e.get('reasoningEffort') == 'medium'
                                               for e in advertised[0].get('supportedReasoningEfforts', [])):
                self.fail('route_refusal', 'requested model/medium not advertised')
            self.identity = dict(protocol=PROTOCOL, binary_sha256=sha(Path(self.binary).read_bytes()),
                model=self.model, provider='openai', effort='medium', service_tier='default',
                login_type='chatgpt', ambient_count=len(declared), disabled_count=len(declared),
                enabled_test_mcp=self.enabled_test, configuration_verified=True)
            return self.identity
        except NativeError:
            self.close()
            raise
        except Exception:
            self.fail('transport', 'hosted initialization failed')

    def routing(self, value):
        fields = {}
        def inspect(container, prefix=''):
            expected = dict(model=self.model, modelProvider='openai', provider='openai',
                            serviceTier='default', serviceTierForTurn='default', effort='medium',
                            reasoningEffort='medium')
            for key, wanted in expected.items():
                if key in container:
                    if container[key] != wanted:
                        self.fail('route_refusal', 'conflicting hosted routing metadata')
                    fields[prefix + key] = container[key]
            for key in ('thread', 'turn'):
                if isinstance(container.get(key), dict):
                    inspect(container[key], prefix + key + '.')
        inspect(value)
        return fields

    def discover_skill(self, skill, deadline):
        """Attest this workspace only; never retain discovery listings or paths."""
        result = self.rpc('skills/list', dict(cwds=[self.workspace], forceReload=True), deadline)
        entries = result.get('data')
        if (not isinstance(entries, list) or len(entries) != 1
                or not isinstance(entries[0], dict) or entries[0].get('cwd') != self.workspace
                or entries[0].get('errors') != []
                or not isinstance(entries[0].get('skills'), list)):
            self.fail('route_refusal', 'workspace skill discovery unavailable')
        enabled = []
        for entry in entries[0]['skills']:
            if not isinstance(entry, dict):
                self.fail('route_refusal', 'invalid skill discovery entry')
            if entry.get('name') == 'intent-sift':
                if type(entry.get('enabled')) is not bool:
                    self.fail('route_refusal', 'ambiguous IntentSift discovery')
                if entry['enabled']:
                    enabled.append(entry)
        expected = Path(self.workspace) / '.agents/skills/intent-sift/SKILL.md'
        if skill is None:
            if enabled:
                self.fail('route_refusal', 'baseline IntentSift discovery contamination')
        elif (Path(skill) != expected or len(enabled) != 1
                or enabled[0].get('path') != str(expected)
                or enabled[0].get('scope') != 'repo'
                or not expected.is_file() or expected.is_symlink()):
            self.fail('route_refusal', 'exact repository skill not discovered')
        self.evidence['skill_discovery'] = dict(verified=True, exact_skill_discovered=skill is not None,
                                              sha256=None if skill is None else sha(expected.read_bytes()))

    def begin(self, skill=None):
        self.start()
        deadline = time.monotonic() + self.timeout
        self.discover_skill(skill, deadline)
        response = self.rpc('thread/start', dict(model=self.model, modelProvider='openai',
            cwd=self.workspace, ephemeral=True, approvalPolicy='never', sandbox='read-only',
            serviceTier='default', developerInstructions=CONTRACT), deadline)
        if (response.get('model') != self.model or response.get('modelProvider') != 'openai'
                or response.get('approvalPolicy') != 'never'
                or response.get('sandbox', {}).get('type') != 'readOnly'
                or response.get('sandbox', {}).get('networkAccess') is not False
                or response.get('serviceTier') not in (None, 'default')):
            self.fail('route_refusal', 'effective thread scope differs')
        self.routing(response)
        self.thread = response['thread']['id']
        self.drain_notifications()
        self.evidence.update(identity=self.identity, thread_id=self.thread,
                             instruction_sources=instruction_metadata(response),
                             effective=dict(provider='openai', model=self.model, service_tier='default',
                                            sandbox='read-only', approval='never', ephemeral=True))
        self.skill = skill
        self.evidence['skill_activation'] = (None if skill is None else
            dict(input_type='skill', name='intent-sift', sha256=sha(Path(skill).read_bytes()),
                 intent='explicit skill input; not independent proof of loading'))
        return self.evidence['instruction_sources']

    def turn(self, messages, number):
        if self.terminal:
            raise NativeError(self.terminal, 'hosted route stopped; no retry')
        # Re-verify effective scope before every inference.
        _, active = self.configuration(time.monotonic() + self.timeout)
        if active != ({SERVER} if self.enabled_test else set()):
            self.fail('route_refusal', 'unexpected active MCP')
        self.drain_notifications()
        inputs = [dict(type='text', text=canonical(messages), text_elements=[])]
        if number == 1 and self.skill:
            inputs.append(dict(type='skill', name='intent-sift', path=str(self.skill)))
        deadline = time.monotonic() + self.timeout
        record = dict(number=number, started_at=time.time(), visible=[], routing=[])
        record['configuration_verified'] = True
        self.evidence['turns'].append(record)
        started = time.monotonic()
        response = self.rpc('turn/start', dict(threadId=self.thread, model=self.model, effort='medium',
            serviceTierForTurn='default', input=inputs, outputSchema=ENVELOPE), deadline)
        record['routing'].append(self.routing(response))
        turn = response['turn']['id']
        record['turn_id'] = turn
        seen, final, count, calls = set(), [], 0, {}
        for _ in range(10000):
            event = self.pending.pop(0) if self.pending else self.read(deadline)
            method, data = event.get('method', ''), event.get('params', {})
            record['routing'].append(self.routing(data))
            if self.notification(method, data):
                continue
            if data.get('threadId') != self.thread or data.get('turnId', turn) != turn:
                self.fail('route_refusal', 'unexpected event binding')
            if method in ('turn/started', 'turn/completed'):
                if data['turn']['id'] != turn:
                    self.fail('route_refusal', 'unexpected turn identity')
                if method == 'turn/completed':
                    if data['turn'].get('status') != 'completed':
                        self.refusal(data['turn'], 'hosted turn refused')
                    if not final or any(status == 'inProgress' for status in calls.values()):
                        self.fail('candidate_failure', 'missing final or unfinished MCP call')
                    record['elapsed_seconds'] = time.monotonic() - started
                    record['status'] = 'completed'
                    record['failed_mcp_calls'] = sum(status == 'failed' for status in calls.values())
                    record['successful_mcp_calls'] = sum(status == 'completed' for status in calls.values())
                    self.configuration(deadline)
                    self.drain_notifications()
                    return final[-1]
            elif method in ('item/started', 'item/completed'):
                item = data['item']
                kind = item.get('type')
                if kind == 'mcpToolCall':
                    if (not self.enabled_test or item.get('server') != SERVER or item.get('tool') not in TOOLS):
                        self.fail('route_refusal', 'unexpected native MCP call')
                    status = item.get('status')
                    if (status not in (('inProgress',) if method == 'item/started' else ('completed', 'failed'))
                            or (method == 'item/started' and item['id'] in calls)
                            or (method == 'item/completed' and calls.get(item['id']) != 'inProgress')
                            or (status == 'completed' and item.get('error') is not None)):
                        self.fail('route_refusal', 'unknown MCP status')
                    calls[item['id']] = status
                    self.evidence['tools'].append(dict(turn=number, call_id=item['id'], server=SERVER,
                        tool=item['tool'], status=status, event=method))
                elif kind == 'agentMessage' and method == 'item/completed':
                    if item['id'] in seen:
                        self.fail('route_refusal', 'duplicate visible item')
                    seen.add(item['id'])
                    text = item['text']
                    count += len(text.encode())
                    if count > self.response_bytes:
                        record['visible'].append(dict(phase=item.get('phase'),
                            text=text.encode()[:max(0, self.response_bytes - (count - len(text.encode())))].decode('utf-8', 'ignore'),
                            truncated=True))
                        self.fail('response_limit', 'visible response exceeded limit')
                    record['visible'].append(dict(phase=item.get('phase'), text=text))
                    if item.get('phase') in (None, 'final_answer'):
                        final.append(text)
                        if len(final) > 1:
                            self.fail('candidate_failure', 'multiple final answers')
                elif kind not in ('agentMessage', 'reasoning', 'userMessage'):
                    self.fail('route_refusal', 'unexpected tool or instruction item')
            elif method == 'item/agentMessage/delta':
                # Keep partial visible content on failure as well as completed messages.
                deltas = record.setdefault('deltas', [])
                available = self.response_bytes - sum(len(s.encode()) for s in deltas)
                deltas.append(data['delta'].encode()[:available].decode('utf-8', 'ignore'))
                if len(data['delta'].encode()) > available:
                    self.fail('response_limit', 'visible delta limit')
            elif method == 'item/mcpToolCall/progress':
                if not self.enabled_test or calls.get(data.get('itemId')) != 'inProgress':
                    self.fail('route_refusal', 'unexpected MCP progress')
            elif method not in ('item/reasoning/summaryTextDelta', 'item/reasoning/textDelta',
                                'item/reasoning/summaryPartAdded', 'thread/tokenUsage/updated',
                                'turn/moderationMetadata'):
                self.fail('route_refusal', 'unexpected hosted event')
        self.fail('transport', 'hosted event limit')


def episode(case, arm, server, skill, max_turns, expected_sources=None,
            reply_mode='exact', aliases=None):
    transcript = [dict(m, source='initial') for m in case['initial_messages']]
    # Visible context is identical and never includes private rubric or future events.
    initial = dict(messages=case['initial_messages'], visible_context=case['visible_context'])
    result = dict(status='running', transcript=transcript, replies=[], native=server.evidence)
    start = time.monotonic()
    try:
        sources = server.begin(skill)
        if expected_sources is not None and sources != expected_sources:
            server.fail('route_refusal', 'host instruction sources differ across matched arms')
        incoming, used = initial, set()
        for turn in range(1, max_turns + 1):
            content = server.turn(incoming, turn)
            transcript.append(dict(role='assistant', content=content, turn=turn))
            envelope = json.loads(content)
            if (not isinstance(envelope, dict) or set(envelope) != {'message', 'questions'}
                    or not isinstance(envelope['message'], str) or not isinstance(envelope['questions'], list)
                    or len(envelope['questions']) > 12
                    or any(not isinstance(q, str) or not q.strip()
                           or (reply_mode == 'exact' and q not in envelope['message'])
                           for q in envelope['questions'])):
                raise ValueError('invalid visible response schema')
            if any(t.get('failed_mcp_calls', 0) for t in server.evidence.get('turns', [])):
                raise NativeError('tool_failure', 'native MCP call failed; completed output preserved')
            if reply_mode == 'exact':
                incoming, receipts = continuation(case, turn, envelope['questions'], used)
            else:
                incoming, receipts = visible_continuation(case, turn, envelope['message'],
                                                         envelope['questions'], used, aliases)
            result['replies'].append(dict(turn=turn, matches=receipts))
            transcript.extend(incoming)
            if not incoming and not any(e['after_turn'] > turn for e in case['later_messages']):
                result['stop_reason'] = 'no-source-continuation'
                break
            # An empty input advances the original checkpoint without inventing a user answer.
        else:
            result['stop_reason'] = 'turn-bound'
        result['status'] = 'ok'
    except NativeError as exc:
        result.update(status='error', failure=exc.record)
    except (ValueError, KeyError, TypeError):
        result.update(status='error', failure=dict(kind='candidate_failure', detail='invalid structured response'))
    except Exception:
        result.update(status='error', failure=dict(kind='transport', detail='hosted protocol failure'))
    finally:
        result['elapsed_seconds'] = time.monotonic() - start
        for record in server.evidence.get('turns', []):
            if 'elapsed_seconds' not in record:
                record.update(elapsed_seconds=max(0, time.time() - record['started_at']), status='failed')
        server.close()
    return result


def run(args):
    cases = [c for c in load_prepared(args.cases) if c['split'] == args.split]
    if not cases:
        raise ValueError('no cases in requested split')
    reply_mode = getattr(args, 'reply_mode', 'exact')
    aliases, alias_sha256 = load_aliases(getattr(args, 'reply_aliases', None), reply_mode, cases)
    output = outside(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    run_id = os.urandom(16).hex()
    # Exclusive create, private mode, no resume, overwrite or implicit retries.
    descriptor = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, 'w', encoding='utf-8') as stream, tempfile.TemporaryDirectory(prefix='intent-sift-direct-') as temp:
        root = Path(temp)
        os.chmod(root, 0o700)
        standalone = unpack(args.skill_archive, args.skill_sha256, root / 'standalone', True)
        package_binding = unpack(args.package_archive, args.package_sha256, root / 'package')
        package = Package(root / 'package')
        material = dict(protocol=PROTOCOL, run_id=run_id, model=args.model, effort=args.effort,
            tier=args.service_tier, adapter='configured-native-app-server', arms=args.arms, split=args.split,
            cases=[dict(case_id=c['case_id'], sha256=digest(c)) for c in cases],
            standalone=standalone, package=package_binding, contract_sha256=digest(CONTRACT),
            response_schema=ENVELOPE, max_turns=args.max_turns, timeout=args.timeout,
            reply_protocol=dict(mode=reply_mode, alias_sha256=alias_sha256),
            response_bytes=args.response_bytes, binary_sha256=sha(Path(args.codex_bin).read_bytes()),
            implementation={p.name: sha(p.read_bytes()) for p in (Path(__file__), ROOT / 'bench/native_codex.py',
                                                                 ROOT / 'bench/data.py', ROOT / 'bench/plugin_eval.py')})
        signature = digest(material)
        failed = False
        for case in cases:
            sources = None
            for arm in args.arms:
                with tempfile.TemporaryDirectory(prefix='episode-', dir=root) as trial:
                    workspace = Path(trial)
                    skill = None
                    if arm != 'baseline':
                        skill = workspace / '.agents/skills/intent-sift/SKILL.md'
                        skill.parent.mkdir(parents=True)
                        skill.write_bytes((root / 'standalone/intent-sift/SKILL.md').read_bytes()
                                          if arm == 'skill' else package.skill_bytes)
                    declaration = None
                    if arm == 'plugin':
                        declaration = dict(enabled=True, command='python3', args=package.launch['args'],
                            cwd=str(package.root), env=dict(INTENT_SIFT_DB=str(workspace / 'private-inbox.sqlite'),
                                PYTHONDONTWRITEBYTECODE='1', PYTHONNOUSERSITE='1'), enabled_tools=list(TOOLS))
                    server = DirectServer(args.codex_bin, args.model, workspace, declaration,
                                          args.timeout, args.response_bytes)
                    result = episode(case, arm, server, skill, args.max_turns, sources,
                                     reply_mode, None if aliases is None else aliases.get(case['case_id']))
                    sources = sources or server.evidence.get('instruction_sources')
                    row = dict(run_signature=signature, signature_material=material,
                        episode_id=digest([run_id, case['case_id'], arm]), case_id=case['case_id'],
                        case_sha256=digest(case), source={k: case[k] for k in ('source', 'revision', 'source_id',
                            'input_sha256', 'line', 'split', 'task_slice')}, arm=arm,
                        skill_sha256=None if skill is None else sha(skill.read_bytes()),
                        actual_native_mcp_calls=sum(t['event'] == 'item/completed' for t in server.evidence['tools']),
                        successful_native_mcp_calls=sum(t['event'] == 'item/completed' and t['status'] == 'completed'
                                                        for t in server.evidence['tools']),
                        failed_native_mcp_calls=sum(t['event'] == 'item/completed' and t['status'] == 'failed'
                                                    for t in server.evidence['tools']),
                        interpretation='Modeled task outputs; native local MCP calls separately recorded.', **result)
                    stream.write(canonical(row) + '\n')
                    stream.flush()
                    os.fsync(stream.fileno())
                    if result['status'] != 'ok':
                        failed = True
                        if result['failure']['kind'] not in SOFT_FAILURES:
                            return 1
    return int(failed)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--codex-bin', required=True)
    parser.add_argument('--model', required=True, choices=MODELS)
    parser.add_argument('--effort', required=True, choices=['medium'])
    parser.add_argument('--service-tier', default='default', choices=['default'], help='Standard route')
    parser.add_argument('--cases', required=True)
    parser.add_argument('--skill-archive', required=True)
    parser.add_argument('--skill-sha256', required=True)
    parser.add_argument('--package-archive', required=True)
    parser.add_argument('--package-sha256', required=True)
    parser.add_argument('--split', required=True, choices=['dev', 'holdout', 'stress'])
    parser.add_argument('--output', required=True)
    parser.add_argument('--arms', nargs='+', choices=ARMS, default=list(ARMS))
    parser.add_argument('--max-turns', type=int, default=4)
    parser.add_argument('--timeout', type=int, default=90)
    parser.add_argument('--response-bytes', type=int, default=65536)
    parser.add_argument('--reply-mode', choices=REPLY_MODES, default='exact',
                        help='exact (historical default) or opt-in grounded visible-normalized replies')
    parser.add_argument('--reply-aliases', help='private UTF-8 alias JSON, at most 65536 bytes; opt-in mode only')
    args = parser.parse_args(argv)
    if (not Path(args.codex_bin).is_absolute() or len(set(args.arms)) != len(args.arms)
            or not 1 <= args.max_turns <= 4 or not 1 <= args.timeout <= 300
            or not 256 <= args.response_bytes <= 1048576):
        parser.error('absolute binary, unique arms and bounded turns/timeout/response required')
    try:
        return run(args)
    except (OSError, ValueError, NativeError):
        # Do not print paths, raw protocol or credential-bearing error messages.
        print('Hosted direct setup failed; no retry or fallback.', file=__import__('sys').stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
