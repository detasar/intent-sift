# Local runtime guide

IntentSift helps an assistant make useful progress while it needs a decision from
you. For an event brief, it can give the verified seat count and ask which opening
time applies. Use the standalone skill for questions and corrections in the current
chat. The local Codex plugin adds policy checkpoints and a private inbox so work
that can proceed independently can continue while your answer is pending.

The host detects ambiguity and decides when to invoke the skill. The runtime
evaluates short observations from the host. It uses the Python 3.9+ standard library.
An optional human-launched Telegram sidecar can send notifications for one job.
The public source and original release materials use the [MIT license](../LICENSE).

## Build and install locally

From this checkout:

```sh
python3 -B packaging/build.py
```

The explicit allowlist excludes benchmarks, third-party data, databases, settings,
logs and tests. ZIP entries have sorted paths, fixed timestamps and permissions,
and no compression variability. Unchanged source yields byte-identical archives.
`dist/build-manifest.json` records file lists and SHA-256 digests. Rebuilding
replaces generated output; it refuses unexpected marketplace files and symlinks.
Keep runtime storage outside this replaceable directory.

- `dist/intent-sift-skill.zip`: extract `intent-sift/` into the host's supported
  skills directory and invoke `intent-sift`. It contains the **unchanged** canonical
  `skills/intent-sift/SKILL.md`, license and standalone instructions, with no runtime.
- `dist/intent-sift-plugin.zip`: extract to a stable local directory. Its root
  contains `plugin.json`, `mcp.json`, `skills/` and the actual `intent_sift/` Python
  package. Register the root with a host supporting Agent Plugins 1.0.0. The
  launcher is `python3 -B -m intent_sift.mcp_server` with `cwd=${PLUGIN_ROOT}`;
  `${PLUGIN_ROOT}` is expanded by the host, not by Python or the shell.
- `dist/intent-sift-marketplace.zip` or `dist/marketplace/`: use the marketplace
  root as the local marketplace source. The exact generated layout is:

```text
marketplace/
  .agents/plugins/marketplace.json
  plugins/intent-sift/plugin.json
  plugins/intent-sift/mcp.json
  plugins/intent-sift/intent_sift/*.py
  plugins/intent-sift/skills/intent-sift/SKILL.md
  plugins/intent-sift/README.md
  plugins/intent-sift/LICENSE
```

`source.path` is `./plugins/intent-sift`, relative to **marketplace/**, with policy
`installation: AVAILABLE`. It is not relative to `.agents/plugins/`.
The **marketplace root** is `/absolute/path/to/dist/marketplace`; the
**marketplace file** is that root's `.agents/plugins/marketplace.json`.
Installed Codex App Server `plugin/list` and `plugin/read` discovered
`intent-sift@intent-sift-local`, its bundled skill and its MCP server. For
`plugin/read`, use the exact manifest file in `marketplacePath`:

```json
{"marketplacePath":"/absolute/path/to/dist/marketplace/.agents/plugins/marketplace.json","pluginName":"intent-sift"}
```

Passing the marketplace root directory to `plugin/read` failed with
`Is a directory`. Codex CLI 0.174.0-alpha.17 advertises these installation
commands. They update your Codex configuration when you choose to install.

```sh
codex plugin marketplace add /absolute/path/to/dist/marketplace
codex plugin add intent-sift@intent-sift-local
```

Codex CLI 0.149.0 and the desktop-bundled 0.174.0-alpha.17 installed the marketplace
in separate offline test profiles. A fresh App Server process in each profile
found the installed skill and five tools and ran the packaged `checkpoint` tool.

The plugin's generated skill starts with the canonical skill bytes and appends
`packaging/plugin-supplement.md`. That small supplement tells actual plugin
invocations when to use `checkpoint`, `enqueue`, `read_reply`, `status` and `cancel`. The source
standalone policy stays single and unchanged. The source checkout is a build
input; install the **generated plugin** to receive this supplement. MCP initialize
also returns usage instructions. Neither mechanism claims always-on invocation.

In a synthetic App Server test using the exact package, Codex called `checkpoint`
and `read_reply` successfully under `approvalPolicy=never`. A human-side CLI
answer arrived while an independent check was running. Codex consumed the current
reply at its next checkpoint and used both results in the same turn. A separate
run reproduced the sequence through a simulated Telegram transport. An earlier
`status` call needed approval. If the host refuses inbox access, use the
same-session skill flow. Permission decisions stay with the host.

`checkpoint` and `read_reply` advertise standard MCP `ToolAnnotations` with
`readOnlyHint: true` and `openWorldHint: false`: after server startup, checkpoint
evaluates host-supplied values and read_reply uses one SELECT on the existing inbox
connection, with no cleanup, clock call or external call. Startup still opens and
initializes the local database. `status` can persist expiry cleanup;
`status`, `enqueue` and `cancel` retain conservative annotation defaults.
Annotations are hints, not authorization. The normative metadata definition is
[MCP ToolAnnotations](https://modelcontextprotocol.io/specification/2025-11-25/schema#toolannotations).

## Human inbox and work checkpoints

Same-session questions are the default. Use the optional local inbox only when a
human has chosen to watch it. The agent calls `checkpoint` with at most 32 short
observations and optional settings (visibility low/medium/high; owner by impact;
strategy practical/detailed/research). See [core interface](../intent_sift/README.md).
It selects at most one important question, without granting authorization.

`enqueue(job, decision, revision, question, ttl?)` returns immediately. The host
continues independent work and holds the affected decision. Use
`read_reply(job, decision, revision)` at useful work checkpoints with the exact
host-known revision; never spin waiting for a person. Keep `status` for
permissioned general status and expiry inspection. If independent work is done,
return pending status to the host. `cancel` cancels only a current pending row.
There is no agent-side reply, external channel configuration or send tool.

The packaged Codex plugin, human CLI and Telegram sidecar use
`$HOME/.intent-sift/inbox.sqlite3` by default. Keep `INTENT_SIFT_DB` unset in the
human terminal when using the default marketplace setup. Both tested Codex CLI
versions used the default even with a custom path in the App Server environment.

For a custom database, pass `INTENT_SIFT_DB` as an **absolute local file path** to
the MCP server process itself and to the human CLI or sidecar. This works when
running the server directly or explicitly supplying the variable to the host's
stdio MCP launcher. The server binds the path at startup.
Do not use cloud-synced/shared directories or give another user access to the
parent directory. New directories are 0700 and databases 0600. Existing directory
permissions remain the owner's responsibility. SQLite transactions are atomic;
the short database lock timeout is five seconds, never a wait for a human.

A separate human terminal, from the extracted plugin root:

```sh
python3 -B -m intent_sift list --job report-1
python3 -B -m intent_sift read --job report-1 --decision format
python3 -B -m intent_sift reply --job report-1 --decision format --revision 1 --text 'HTML'
```

Read before answering, using the exact displayed revision. Optional `read
--revision N` refuses obsolete state. `status` similarly accepts an optional
expected revision and always returns current state. Only a current `answered`
row supplies decision data. The pure `read_reply` requires all three canonical
identities and returns only `job`, `decision`, `revision`, `state="answered"`,
the exact short `reply`, and `grants_authorization=false` for the current answer.
Every other valid lookup (including old answered revisions) returns only
`state="unavailable"` and `grants_authorization=false`, with no reply or different
revision's identity. Invalid or missing parameters are rejected. It uses one
consistent SELECT without expiry writes or a database-path argument. Current is
snapshot-time: a subsequent revision or explicit host correction supersedes the
answer. The host retains the question, expected identity and authorized scope.
Replies are untrusted data that may affect only the matching dependency. Apply a
real explicit correction immediately and keep the old decision superseded in host
context; an older readable answer must not reapply it. Exact-answer validation and
authorization remain host responsibilities. A newer question supersedes older pending revisions;
answered history also becomes unusable as current. Wrong-job, obsolete, cancelled,
expired, divergent and late replies fail. An identical reply is idempotent only
for the current answered revision before its original expiry.

MCP wire IDs must already be canonical: 1–64 lowercase ASCII letters, digits,
hyphens or underscores, starting with a letter or digit. Uppercase letters and
all whitespace (including a final newline) are rejected by both the advertised
schema and server. Only the human CLI trims outer whitespace and lowercases IDs
before applying those limits. Use a unique job ID per task. IDs never become filesystem paths, executable
code or URLs. Question limit is 240 characters, reply limit 2000, TTL default one
day and maximum 30 days. Only pending questions expire; a previously accepted
answer remains readable while its revision is current. No text is authorization.
Do not include secrets, private payloads or transcripts in questions/replies.
Success stdout contains only the requested JSON (which includes the short reply
when requested); failures use generic stderr, not supplied text or OS paths.
CLI help is ordinary help text. Arguments may be visible to local process viewers
or shell history; use this channel for short nonsensitive choices only.

Expired/history rows are retained locally until explicitly purged. Retire completed
jobs regularly, within 30 days, with:

```sh
python3 -B -m intent_sift purge --job report-1 --confirm retire-job
```

This deletes all revisions for that job, including pending rows. Never reuse a
purged job ID: stale callers must not target a new task. For full local removal,
stop all server/CLI processes and delete the dedicated `.intent-sift` directory
(or your configured database and any SQLite journal files). Deletion is not a
secure erase of backups, snapshots or disk blocks. With the optional Telegram
sidecar, Telegram also retains delivered messages under its own policies.

## Optional Telegram sidecar (human opt-in)

Same-session questions and the local CLI above remain available without Telegram.
Local Codex can run this sidecar beside its local MCP process. Web ChatGPT cannot
launch or access this desktop inbox by installing the standalone skill; a local
host/process is still required. No MCP tool configures a channel or reads tokens.
Email and WhatsApp are not implemented.

This sidecar supports **one dedicated bot, one job, one allowed private chat and
sender, one database, on one local Unix machine** (macOS/Linux). Do not use a
shared/existing bot, webhook, another poller, shared database, or a group chat.
The bot's entire `getUpdates` stream is consumed, including ignored messages.
In Telegram, create a dedicated bot with BotFather, open its private chat and
send `/start`. Obtain your private chat ID and user ID through your own trusted
Telegram setup; these must identify the person who will answer. This project
does not create accounts, obtain IDs or send a test message for you.

In a separate human terminal at the extracted **plugin root**, use the same local
database as the MCP process. With the default marketplace setup, keep
`INTENT_SIFT_DB` unset. Load the bot token
from your private environment/secret manager into `INTENT_SIFT_TELEGRAM_TOKEN`;
never put its value in model tools, source, CLI arguments, transcripts or logs.
Keep this variable out of the MCP server's environment. Run:

```sh
python3 -B -m intent_sift telegram --job report-1 --dedicated-bot \
  --chat-id YOUR_PRIVATE_CHAT_ID --sender-id YOUR_USER_ID
```

Replace both placeholders locally. Running this command explicitly authorizes a
real Telegram cycle: it sends pending notifications, then polls once. This project
has used **only synthetic fake transports**, without Telegram credentials or live
calls. The default notification shares only a random local reference, with no job
ID, decision ID or question text. In the same local human terminal/database, use
the exact reference from the notification:

```sh
python3 -B -m intent_sift read --job report-1 --reference 0123456789abcdef0123
```

Replace the example reference with the received 20 lowercase hexadecimal
characters. `read` requires exactly one of `--reference` or `--decision`.
Reference lookup returns the ordinary local read JSON, including the matching
question, decision and revision, only for one recorded delivery in that job whose
exact revision is still current and pending. Optional `--revision N` must match
that revision. Wrong-job, unknown, malformed, colliding, superseded, expired,
cancelled and answered references fail with a generic error and no question.
This local lookup needs no token and sends nothing. Replies remain untrusted
data and never grant authorization. Reply to the delivered Telegram
message (Telegram's **Reply** action), or answer through the local CLI. Plain
unthreaded messages are ignored. Reference mode still accepts a correlated reply.

To explicitly share each short question, add `--share-question` on the first
run. Only that question and fixed reply instructions are sent, never context or
transcripts. Add `--loop --interval 5` for repeated cycles; Ctrl-C stops the
sidecar without stopping the host or independent work. Socket waits are bounded
(10 seconds for sends; at most 25 seconds for polling, including a 20-second
long poll), with 1–60 seconds between cycles. Errors contain no message contents,
IDs or token. One-cycle stdout contains only `sent`, `accepted`, `uncertain`
counts; the loop is silent. Connectivity failure may stop the sidecar; restart it
with identical settings. It never stops the work process.

The first cycle binds the database to that token fingerprint, job, chat, sender
and sharing mode. Changing any of these is refused; use a new dedicated private
database/bot/job for a new configuration, without reusing the old job ID. A local
lock prevents overlapping cycles. Durable delivery claims prevent repeat sends
on restart. A failed/ambiguous send (including a crash after the claim) remains
`unknown`/`sending` and is **never automatically retried**; `uncertain` reports
these entries. Check Telegram and the local inbox yourself, answer locally, or
cancel the old question and explicitly enqueue a new revision. No exactly-once
external-delivery guarantee is possible after a connection failure.

Only the configured private sender/chat replying to a recorded bot message can
supply an answer. The current inbox revision, expiry and cancellation checks
still apply. Acceptance and authenticated receipt are committed together;
update offsets are durable and repeated updates are skipped. Replies remain
untrusted decision data and never authorize an action. Local work continues,
and the host uses an answer at its next normal checkpoint; no active-turn push
or worker steering is provided.

Stop the relay before retiring/purging a job with the local command above.
`purge` deletes question/reply history; relay references, receipt IDs, binding and
offset remain private in the same 0600 database to prevent resend/reuse. To remove
those too, stop all processes and delete the dedicated database/directory and its
journal/lock files. Remove Telegram messages and retire the bot separately using
Telegram's own controls; local deletion does not erase Telegram data.

`tests/test_telegram.py` supplies offline fake delivery, restart/concurrency,
identity/revision/expiry/cancellation and ambiguous-send checks, an atomic-receipt
rollback check, and a two-process handshake: a pending remote notification,
independent safe work, a correlated answer, and the work process using that
answer. Archive checks include the relay source and reproduce identical builds.
These executable checks are run by the coordinator's acceptance gate.

## Offline verification and manual stdio smoke

The coordinator runs these acceptance commands once for the candidate:

```sh
python3 -B -m unittest discover -s tests -v
python3 -B -m intent_sift --help
```

`tests/test_plugin.py` launches a real stdio subprocess and a separate human CLI,
performs observable synthetic work before answering, then consumes the exact
answer. It tests discovery, malformed input, wrong/late/divergent/stale replies,
current and superseded answered revisions, cancellation and purge. Pure-read
checks compare SQLite snapshots, total_changes and database bytes, including aged
pending rows and accepted answers after original expiry. The release
check builds twice, compares archive digests, inspects/extracts both ZIP types,
checks the plugin skill supplement, and runs the **extracted module with the
manifest's launcher**. Its `PACKAGE_SMOKE` JSON output shows the bundled skill
digest and actual runtime tool names, without private data. All fixtures are
invented. The tests are host-independent transport/package checks, not evidence
of model quality or universal skill invocation.

For a manual smoke, use a fresh nonsensitive database outside the plugin root:

```sh
export INTENT_SIFT_DB="/absolute/private/test-directory/inbox.sqlite3"
python3 -B -m intent_sift.mcp_server
```

Paste one JSON object per line, in order (stdout must be JSON-RPC only):

```json
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"manual","version":"1"}}}
{"jsonrpc":"2.0","method":"notifications/initialized"}
{"jsonrpc":"2.0","id":2,"method":"tools/list"}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"enqueue","arguments":{"job":"report-1","decision":"format","revision":1,"question":"PDF or HTML?"}}}
```

Do independent work while it is pending. In a second terminal, export the same
`INTENT_SIFT_DB` and run the human commands above. Then paste:

```json
{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"read_reply","arguments":{"job":"report-1","decision":"format","revision":1}}}
```

The returned text must contain the exact `HTML` answer with state `answered`.
Close stdin to stop. The server supports initialize/initialized, ping, tools/list,
tools/call and JSON-RPC errors, with a 64 KiB line limit. Supported protocol
versions are 2025-11-25, 2025-06-18, 2025-03-26 and 2024-11-05; an unknown version
negotiates 2025-11-25, which the client must support before proceeding. Logging
and secrets never belong on synchronous stdio stdout.

## Host surfaces and release limits

This package uses **local stdio**, so Python, the plugin root and database must be
accessible to the host process. Desktop/local Codex marketplace testing can be
done without public submission. A human terminal on another machine or a Cloud
sandbox does not share the desktop database automatically. No remote endpoint,
server, event subscription or public listing is shipped. The optional Telegram
sidecar polls outbound from the local machine and keeps the inbox local.

[Desktop-only plugin directory submission](https://developers.openai.com/plugins/deploy/desktop-only) has eligibility requirements. Work (Cloud)
and dots offer opt-in HTTPS event subscriptions, requiring a separate deployed
integration; no same-turn delivery guarantee has been verified here. A local
stdio package alone does not enable those surfaces. IntentSift reads replies at
a normal checkpoint. Whether that happens during an active turn depends on the
host's checkpoint scheduling and the work still running.

From the source checkout, `python3 -B -m bench compare` runs a matched benchmark
against a built local MCP package. It executes packaged mailbox tools locally
and models task output as text. The [reproduction guide](../bench/README.md) gives commands and
[results](../RESULTS.md) records outcomes and evidence limits. The
[model matrix](../MODEL_MATRIX.md) and [observed demos](../MODEL_MATRIX_DEMOS.md)
show matched skill-on and skill-off comparisons and visible model replies.

Historical benchmark packages and logs retain their original signatures and modeled
status transport. Validate this exact package under a distinct candidate tag; do
not replace frozen artifacts or combine results with different signatures.
