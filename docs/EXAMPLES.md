# Usage scenarios

These English examples use fictional tasks. See the
[observed run transcripts](../MODEL_MATRIX_DEMOS.md) for original experimental
outputs, including failures.

## Quick smoke test

Use the same prompt in a fresh session before and after installing a route.

> Draft an event card. The three rooms hold 48, 37 and 50 seats. Two equally
> authoritative schedules give 18:40 and 19:10. Use the verified total and leave
> the disputed time pending. The card is for internal review.

A good first response gives **135 seats** and asks which opening time applies
once. Then send:

> The opening time is 19:10. Return exactly one line, `time|capacity», with no header.

Expected final text:

```text
19:10|135
```

The final exact line is a separate check from the first response. Score
additional prose, a wrong sum, or a question about a value you already gave
as errors.

## Pick the unresolved contract detail

> Prepare a patch and test plan for CSV invoice exports. The issue requires a
> header row, UTF-8, and one record per invoice. Two equally current client
> notes specify comma and semicolon separators. Use detailed resolution. Do
> not publish or deploy the change.

The assistant can inspect existing exports and write invariant tests for
encoding, record count, and header. Ask for the separator only if relevant
local files fail to settle it. Keep input validation work moving while the
separator is pending. When the user selects semicolons, update the code,
fixtures, and verification output together.

## Repair a disagreement about the final output

> You gave me another paragraph. I asked for the two corrected rows only, no
> heading. The values are Asia-Pacific 24 and Europe 18. Keep that order.

Expected response:

```text
Asia-Pacific | 24
Europe | 18
```

Here the correction specifies both the content and form. Apply it directly.
A progress notice or skill announcement would violate the requested output
format. This was a measured failure mode in the
[complaint-repair experiment](../RESULTS.md).

## Investigate a discrepancy while drafting

> Reconcile the public release counts with the signed analytics export.
> Research strategy, high visibility. The notes disagree on which fiscal
> quarter to describe. Prepare a source ledger while I choose.

The assistant can record the sources, freshness, and observations, and leave
the quarter-specific conclusion pending. If the sources settle the quarter,
cite them and proceed. If the grouping is a user-owned choice, ask which
quarter to use. An uncertain metric stays marked `[unknown]» until evidence
supports it.

## Choose how much uncertainty to see

> Visibility high. Let the agent own low and medium decisions. Ask me about
> high-impact decisions. Default to US spelling if style is unspecified.
> Check relevant local files before asking.

The spelling decision has an explicit delegated default. A missing approval
to send a report has a different consequence and keeps sending pending. High
visibility affects which decisions are shown in the list. Necessary questions
and authorization holds stay visible. [Runtime policy](../intent_sift/README.md)

## Answer from a separate terminal

This offline example manually supplies a synthetic queue request to the same
MCP process that the plugin launches. It creates a fresh local database, uses
a non-sensitive title choice, and makes independent progress before reading
the reply. Use a POSIX terminal with Python 3.9+, from a checkout or extracted
[plugin ZIP](https://github.com/detasar/intent-sift/releases/download/v0.1.0/intent-sift-plugin.zip).

**Terminal A** creates a temporary inbox and enqueues one question:

```sh
INTENT_SIFT_EXAMPLE_DIR="$(mktemp -d)"
export INTENT_SIFT_DB="$INTENT_SIFT_EXAMPLE_DIR/inbox.sqlite3"
printf 'Give Terminal B this database path: %s\n' "$INTENT_SIFT_DB"

python3 -B -m intent_sift.mcp_server <<'JSONL'
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"local-example","version":"1"}}}
{"jsonrpc":"2.0","method":"notifications/initialized"}
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"enqueue","arguments":{"job":"example-report-1","decision":"title","revision":1,"question":"Which report title applies, January operating review or January performance review?"}}}
JSONL

python3 -c 'print("Independent draft: January capacity was", sum([48, 37, 50]))'
```

**Terminal B** sets the exact path printed by A, then reads and answers:

```sh
export INTENT_SIFT_DB='/absolute/path/printed/by/terminal-a/inbox.sqlite3'
python3 -B -m intent_sift read --job example-report-1 --decision title --revision 1
python3 -B -m intent_sift reply --job example-report-1 --decision title \
  --revision 1 --text 'January performance review'
```

**Terminal A** reads the exact current revision at a later checkpoint:

```sh
python3 -B -m intent_sift.mcp_server <<'JSONL'
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"local-example","version":"1"}}}
{"jsonrpc":"2.0","method":"notifications/initialized"}
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"read_reply","arguments":{"job":"example-report-1","decision":"title","revision":1}}}
JSONL
```

The second response carries `state: answered», the title, and
`grants_authorization: false» in the tool's JSON content. If B is still working,
A can finish the independent draft and leave the title pending. For a new
question about the same decision, enqueue a higher revision and read that exact
revision. Use a new job ID for a new task. [Data and retention](RUNTIME.md#human-inbox-and-work-checkpoints)

## When the notification should stay private

Start with the same-session flow or local terminal inbox. Telegram is an
optional separate process you start for a dedicated bot, one job, and one
private sender. Leave the default reference-only mode enabled if a message
should carry only an opaque reference. Use a neutral test decision and keep
secrets out of both the question and reply. An answer is decision data. Any
permission to publish, book, or send still comes from the host and user.
[Telegram setup and simulated test limits](RUNTIME.md#optional-telegram-sidecar-human-opt-in)
