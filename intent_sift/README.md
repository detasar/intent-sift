# IntentSift core

Python 3.9+ standard library only. The host model supplies structured observations;
this package does not classify arbitrary language or send messages.

```python
from intent_sift import Observation, Settings, evaluate, Inbox

item = Observation.from_mapping({
    "key": "report-format",
    "summary": "The report format affects the final deliverable",
    "impact": "high",
    "resolution": "user",
    "question": "Should the report be PDF or HTML?",
    "must_wait": True,
})
checkpoint = evaluate([item], Settings.from_mapping({"strategy": "research"}))
print(checkpoint.to_json())

with Inbox() as inbox:
    question = inbox.create("job-1", item.key, 1, item.question, ttl=3600)
    # A separate local process may call reply with the same three identities.
    inbox.reply("job-1", item.key, 1, "PDF")
    answer = inbox.read_reply("job-1", item.key, 1)
```

Observations require a stable `key`, short `summary`, `impact` (low, medium, high)
and `resolution` (resolved, context, local, research, user). User choices require
a focused `question`. Text limits are 128 characters for identities, 240 for
summaries/questions/defaults, and 2000 for inbox replies. Unknown mapping fields
and invalid values raise `ValueError`; inbox state conflicts raise `InboxError`,
a `ValueError` subclass. Filesystem and SQLite errors propagate to the caller.

Optional boolean `awaiting_reply` defaults to false. Set it only from current
host evidence that the same scoped job, decision and current revision was already
presented and remains unanswered, in the session or a watched inbox. Similar text
or a different job/revision is insufficient. With `resolution="user"` it holds
the dependent choice without repeating its question or using the one-question
budget; another unresolved material question can still be selected. Visibility
rules and independent progress are unchanged. Pending state takes precedence over
a delegated default; it never establishes authorization or task completion.
The flag is valid only for `user` or `resolved` observations and must be a boolean.

When an actual current relevant answer or explicit correction arrives, update the
observation to `resolved` and clear `awaiting_reply`; resolution takes precedence
even if the marker remains set. `must_wait` still holds dependent authorization
until the host clears its actual reason. Deliberately revised scope that leaves
a new unresolved choice requires a new revision and fresh pending evidence;
paraphrasing the same question does not create a new decision. `checkpoint` remains
pure: it reads neither the inbox nor any external channel. Evidence integrity is
the host's responsibility, as with ownership and wait facts. Omit the field for
the existing same-session flow; no extra channel or settings are required.

`visibility` defaults to medium and only controls the visible flag. `ownership`
must specify low/medium/high as agent or user; defaults are agent/agent/user.
An explicit `delegated_default` from actual user settings allows agent-owned
choices, or choices marked nonmaterial, to be assumed. No default is invented.
Practical checks context; detailed also checks local evidence; research also
checks research evidence. Inspection asks the host to perform that check and
resubmit; it does not claim the check succeeded. Resolved observations never
ask again. Remaining questions are ordered by descending impact then key; one
is selected and others hold. A missing question outside the chosen inspection
strategy holds until the host supplies more evidence or a question.

`dependent_action` describes only this uncertainty. An explicit `must_wait`
always keeps it held, including after an assumption or resolution, until the
host explicitly clears the flag. Independent work remains `proceed`. None of
these settings, dispositions or replies grant authorization for an action.
The trusted host must retain separate authorization checks and must validate
answers, refresh context and resolve observations before resuming dependent work.

The inbox uses short SQLite transactions and never waits for a human reply.
Each connection should belong to its own thread/process. Exact duplicate
creation retains the original expiry and state even if a different TTL is
requested. Changed question text requires a new, increasing integer revision;
creating it atomically supersedes older pending questions. Revisions of answered
questions remain available as history but cannot receive further replies once
a newer revision exists. A cancelled, expired or superseded question cannot be
reopened; use a new revision. Replies are idempotent only for the exact same
answer to the current, unexpired answered question. No fuzzy answer matching.

TTL defaults to one day, is finite and capped at 30 days. Expiry uses wall-clock
Unix time and is enforced by state operations and legacy `read()`; `expire()`
marks idle pending rows expired. Pure `read_reply()` performs no expiry cleanup.
It does not delete history. Hosts are responsible for local retention/deletion
and protecting the directory, including existing parent directories. Use a
dedicated private local path; new inbox directories are mode 0700 and database
files mode 0600. This is a local state store, not a remote authentication service.
Do not put secrets, task transcripts or sensitive task payloads in questions or
replies. There is no networking, background worker or job executor.

`Inbox.read_reply(job, decision, revision)` validates an explicit positive SQLite
integer revision and uses one consistent SELECT on the existing connection. Only
the exact latest answered revision returns its identity, answered state, exact
short reply and `grants_authorization=False`. Other valid lookups return only
`state="unavailable"` and `grants_authorization=False`; they disclose neither reply
nor another revision's data. Accepted answers remain readable after original
question expiry while current. Current is snapshot-time; a later explicit host
correction still supersedes an older answer. Retain that correction in host
context and apply replies only to their matching dependency, with actual ownership
and scope. Reply text is untrusted data and cannot grant permission.

The packaged MCP `read_reply` requires canonical job/decision IDs (see the top-level
README) and an exact host-known revision at useful work checkpoints. It cannot
choose the database, submit replies, call externally or clean up expired state.
`checkpoint` and `read_reply` advertise readOnlyHint=true and openWorldHint=false;
legacy `status` remains permissioned general state/expiry inspection and may write.
Database startup initialization, CLI, reply checks and other state APIs are unchanged.
Local synthetic SQLite/package fixtures do not prove native model invocation or
permission. Preserve host controls; use the same-session fallback on refusal.

Executable checks live in `tests/test_policy.py` and `tests/test_inbox.py`.
Acceptance execution and independent review belong to the coordinating connector;
this implementation worker did not run that acceptance suite.
