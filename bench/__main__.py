"""CLI; all raw data and results are private files outside the repository."""
import argparse
import json
from pathlib import Path
import sys

from .data import canonical, load_prepared, outside, prepare
from .runner import Ollama, context_value, run, summary, think_value
from .evidence import EvidenceOllama, regrade
from . import plugin_eval, supplemental
from .native_codex import AppServer, NativeBackend, options as native_options


def main(argv=None):
    parser = argparse.ArgumentParser(description='IntentSift local-only adaptation benchmark (no model auto-download)')
    commands = parser.add_subparsers(dest='command', required=True)
    prep = commands.add_parser('prepare', help='adapt pinned local source files, select 76 rows and 12 original dialogues')
    prep.add_argument('--sources', required=True, help='private directory containing the five pinned source files')
    prep.add_argument('--output', required=True, help='new private JSONL outside repository')
    prep.add_argument('--manifest', required=True, help='new metadata-only JSON selection manifest')
    prep.add_argument('--seed', type=int, default=1729)
    extra = commands.add_parser('prepare-supplemental', help='adapt reserved private Muddle or Drift sources offline')
    extra.add_argument('--source', choices=('muddle', 'drift'), required=True)
    extra.add_argument('--input', required=True, help='private Muddle directory or pinned Drift tar archive')
    extra.add_argument('--output', required=True, help='new private prepared JSONL outside repository')
    execute = commands.add_parser('run', help='paired baseline/eager/actual-skill local evaluation; resume same output')
    execute.add_argument('--cases', required=True)
    execute.add_argument('--output', required=True, help='append-only raw JSONL outside repository')
    execute.add_argument('--candidate-model', required=True)
    execute.add_argument('--simulator-model', required=True, help='independent local answer adjudicator and blind judge')
    execute.add_argument('--split', choices=('dev', 'holdout', 'stress', 'all'), default='dev')
    execute.add_argument('--seed', type=int, default=1729)
    execute.add_argument('--endpoint', default='http://127.0.0.1:11434')
    execute.add_argument('--timeout', type=int, default=90)
    execute.add_argument('--max-tokens', type=int, default=512)
    execute.add_argument('--candidate-think', type=think_value, default=False,
                         metavar='{false,true,low,medium,high}', help='native candidate reasoning setting (default: false)')
    execute.add_argument('--simulator-think', type=think_value, default=False,
                         metavar='{false,true,low,medium,high}', help='native simulator/judge reasoning setting (default: false)')
    execute.add_argument('--context-tokens', type=int, default=8192,
                         help='shared context window, 512..131072 tokens (default: 8192)')
    compare = commands.add_parser('compare', help='v2 matched baseline/skill/real packaged MCP; no inline judge')
    for name in ('cases', 'output', 'candidate-model', 'simulator-model', 'package-root'):
        compare.add_argument('--' + name, required=True)
    compare.add_argument('--arms', nargs='+', choices=plugin_eval.ARMS, default=list(plugin_eval.DEFAULT_ARMS))
    compare.add_argument('--expected-arms', nargs='+', choices=plugin_eval.ARMS, default=list(plugin_eval.DEFAULT_ARMS))
    compare.add_argument('--profile', choices=plugin_eval.PROFILES, default=plugin_eval.FULL,
                         help='explicit versioned host profile; full remains the historical default')
    compare.add_argument('--pending-decisions', action='store_true',
                         help='opt-in stable pending reference host; host-question, packaged-policy or single-pass profile and awaiting_reply package required')
    compare.add_argument('--pending-scope-context', action='store_true',
                         help='experimental plugin-only prior scope data; requires --pending-decisions and packaged-policy or single-pass')
    compare.add_argument('--settings', help='public trusted settings JSON file; identical across arms')
    compare.add_argument('--split', choices=('dev', 'holdout', 'stress', 'all'), default='dev')
    compare.add_argument('--seed', type=int, default=1729)
    compare.add_argument('--endpoint', default='http://127.0.0.1:11434')
    compare.add_argument('--timeout', type=int, default=90)
    compare.add_argument('--max-tokens', type=int, default=512, help='total candidate tokens per turn, shared by plugin phases')
    compare.add_argument('--candidate-output-tokens', type=int,
                         help='optional candidate-only 32..4096 token limit; Ollama single-pass only; must leave input context space')
    compare.add_argument('--context-tokens', type=int, default=8192)
    compare.add_argument('--candidate-think', type=think_value, default=False)
    compare.add_argument('--simulator-think', type=think_value, default=False)
    compare.add_argument('--native-codex-bin', metavar='ABSOLUTE', help='opt-in owned App Server candidate transport; single-pass only')
    compare.add_argument('--native-effort', choices=('medium',), help='required explicit native candidate effort')
    compare.add_argument('--native-response-bytes', type=int, help='equal maximum visible response bytes, 256..1048576; native default 65536')
    report = commands.add_parser('summarize', help='summarize one signature, retaining failures and unmatched cases')
    report.add_argument('--input', required=True)
    grade = commands.add_parser('regrade', help='blind evidence grading of frozen transcripts; no candidate replay')
    grade.add_argument('--cases', required=True, help='unchanged private prepared cases JSONL')
    grade.add_argument('--responses', required=True, help='private frozen raw run JSONL (one signature)')
    grade.add_argument('--output', required=True, help='separate append-only private v2 evidence JSONL')
    grade.add_argument('--frozen-skill', help='exact frozen UTF-8 skill file; decoded text must match signed v1 hash')
    grade.add_argument('--package-root', help='v2 exact frozen generated package (optional relocation)')
    grade.add_argument('--grader-model', required=True, help='independent local model, distinct name and digest')
    grade.add_argument('--arms', nargs='+', required=True, help='all expected conditions, including absent arms')
    grade.add_argument('--split', choices=('dev', 'holdout', 'stress', 'all'), default='all')
    grade.add_argument('--seed', type=int, default=1729)
    grade.add_argument('--endpoint', default='http://127.0.0.1:11434')
    grade.add_argument('--timeout', type=int, default=90)
    grade.add_argument('--max-tokens', type=int, default=2048)
    grade.add_argument('--context-tokens', type=int, default=8192)
    grade.add_argument('--grader-think', type=think_value, default=False,
                       metavar='{false,true,low,medium,high}')
    args = parser.parse_args(argv)
    try:
        if args.command == 'prepare':
            result = prepare(args.sources, args.output, args.manifest, args.seed)
        elif args.command == 'prepare-supplemental':
            result = supplemental.prepare(args.source, args.input, args.output)
        elif args.command == 'run':
            result = run(load_prepared(args.cases), Ollama(args.endpoint, args.timeout, args.max_tokens,
                                                         context_value(args.context_tokens)),
                         args.candidate_model, args.simulator_model, args.output, args.seed, args.split,
                         candidate_think=args.candidate_think, simulator_think=args.simulator_think)
        elif args.command == 'compare':
            plugin_eval.pending_scope_contract(args.pending_scope_context, args.pending_decisions, args.profile)
            plugin_eval.candidate_output_limit(args.candidate_output_tokens, args.profile,
                context_value(args.context_tokens), bool(args.native_codex_bin))
            response_bytes = args.native_response_bytes
            if args.native_codex_bin and response_bytes is None:
                response_bytes = 65536
            native_options(args.native_codex_bin, args.profile, args.candidate_model,
                           args.native_effort, response_bytes)
            if args.native_codex_bin and args.candidate_think is not False:
                raise ValueError('use --native-effort medium; candidate-think is for Ollama')
            backend = Ollama(args.endpoint, args.timeout, args.max_tokens, context_value(args.context_tokens))
            server = AppServer(args.native_codex_bin, args.timeout, response_bytes) if args.native_codex_bin else None
            try:
                if server:
                    backend = NativeBackend(backend, server)
                result = plugin_eval.run(load_prepared(args.cases), backend,
                    args.candidate_model, args.simulator_model, args.output, args.package_root,
                    args.seed, args.split, args.arms, args.expected_arms,
                    settings=json.loads(Path(args.settings).read_text()) if args.settings else None,
                    candidate_think='medium' if server else args.candidate_think,
                    simulator_think=args.simulator_think, profile=args.profile,
                    pending_decisions=args.pending_decisions, pending_scope_context=args.pending_scope_context,
                    candidate_output_tokens=args.candidate_output_tokens)
            finally:
                if server:
                    server.close()
        elif args.command == 'regrade':
            result = regrade(args.cases, args.responses, args.output,
                             EvidenceOllama(args.endpoint, args.timeout, args.max_tokens,
                                            context_value(args.context_tokens)),
                             args.grader_model, args.arms, args.split, args.seed, args.grader_think,
                             skill_path=args.frozen_skill, package_root=args.package_root)
        else:
            with outside(args.input).open(encoding='utf-8') as stream:
                rows = [json.loads(raw) for raw in stream]
                result = (plugin_eval.summary(rows) if rows and rows[0].get('edition') in plugin_eval.VERSIONS
                          else summary(rows))
        print(canonical(result))
        # Inference/judging failures are evidence, and also produce a nonzero CLI status.
        return int(bool(result.get('unscored_cases')))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(canonical(dict(status='error', error=str(exc))), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
