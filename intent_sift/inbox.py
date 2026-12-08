"""Private SQLite inbox, with one current revision per (job, decision).

Use a dedicated local directory (default .intent-sift/). Store only short
questions and replies, never transcripts or secrets. Replies are decision data,
not permission to execute actions. No background process is required: state
operations expire overdue pending rows; read_reply() is a pure SELECT.
Call expire() for idle cleanup.
"""

import json
import math
import os
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

from .policy import _text


class InboxError(ValueError):
    """Invalid identity or prohibited state transition."""


class Inbox:
    MAX_TTL = 30 * 24 * 60 * 60

    def __init__(self, path=".intent-sift/inbox.sqlite3", clock=time.time):
        self.path = Path(path)
        self.clock = clock
        # parents=True applies mode only to the leaf; create every ancestor
        # separately so a permissive umask cannot expose new directories.
        # exist_ok leaves permissions on existing directories untouched.
        for directory in reversed((self.path.parent, *self.path.parent.parents)):
            directory.mkdir(mode=0o700, exist_ok=True)
        # Never follow a database symlink or expose a newly created file.
        flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
        fd = os.open(str(self.path), flags, 0o600)
        try:
            os.fchmod(fd, 0o600)
        finally:
            os.close(fd)
        self.connection = sqlite3.connect(str(self.path), timeout=5, isolation_level=None)
        self.connection.row_factory = sqlite3.Row
        try:
            self.connection.execute("PRAGMA journal_mode=DELETE")
            with self._transaction():
                self.connection.execute("""CREATE TABLE IF NOT EXISTS questions (
                    job TEXT NOT NULL, decision TEXT NOT NULL, revision INTEGER NOT NULL,
                    question TEXT NOT NULL, created REAL NOT NULL, expires REAL NOT NULL,
                    state TEXT NOT NULL, reply TEXT,
                    PRIMARY KEY(job, decision, revision)
                )""")
        except Exception:
            self.connection.close()
            raise

    def close(self):
        self.connection.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    @contextmanager
    def _transaction(self):
        # A sidecar may atomically record a receipt around reply(). Nested
        # operations retain their own rollback boundary using a savepoint.
        nested = self.connection.in_transaction
        self.connection.execute("SAVEPOINT inbox_nested" if nested else "BEGIN IMMEDIATE")
        try:
            yield
            self.connection.execute("RELEASE inbox_nested" if nested else "COMMIT")
        except BaseException:
            if nested:
                self.connection.execute("ROLLBACK TO inbox_nested")
                self.connection.execute("RELEASE inbox_nested")
            else:
                self.connection.execute("ROLLBACK")
            raise

    def _now(self):
        value = self.clock()
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise InboxError("invalid clock")
        return value

    @staticmethod
    def _identity(job, decision, revision):
        _text(job, "job", 128)
        _text(decision, "decision", 128)
        if type(revision) is not int or not 1 <= revision <= 9223372036854775807:
            raise InboxError("revision must be a positive SQLite integer")

    def _expire(self, now):
        return self.connection.execute(
            "UPDATE questions SET state='expired' WHERE state='pending' AND expires<=?", (now,)
        ).rowcount

    def _row(self, job, decision, revision):
        row = self.connection.execute(
            "SELECT * FROM questions WHERE job=? AND decision=? AND revision=?",
            (job, decision, revision)).fetchone()
        if row is None:
            raise InboxError("unknown job, decision or revision")
        return dict(row)

    def _current(self, job, decision):
        return self.connection.execute(
            "SELECT MAX(revision) FROM questions WHERE job=? AND decision=?",
            (job, decision)).fetchone()[0]

    def create(self, job, decision, revision, question, ttl=86400):
        """Atomically create; a newer revision supersedes pending older rows.

        Exact duplicate creation returns existing state and never extends expiry.
        Revision changes are explicit host decisions, not inferred from replies.
        """
        self._identity(job, decision, revision)
        _text(question, "question")
        if isinstance(ttl, bool) or not isinstance(ttl, (int, float)) or not math.isfinite(ttl) or not 0 < ttl <= self.MAX_TTL:
            raise InboxError("ttl must be finite, positive and at most 30 days")
        with self._transaction():
            now = self._now()
            self._expire(now)
            current = self._current(job, decision)
            if current is not None and revision < current:
                raise InboxError("stale revision")
            if revision == current:
                row = self._row(job, decision, revision)
                if row["question"] != question:
                    raise InboxError("conflicting duplicate question")
                return row
            self.connection.execute(
                "UPDATE questions SET state='superseded' WHERE job=? AND decision=? AND state='pending'",
                (job, decision))
            self.connection.execute(
                "INSERT INTO questions VALUES (?, ?, ?, ?, ?, ?, 'pending', NULL)",
                (job, decision, revision, question, now, now + ttl))
            return self._row(job, decision, revision)

    def read(self, job, decision, revision):
        self._identity(job, decision, revision)
        with self._transaction():
            self._expire(self._now())
            return self._row(job, decision, revision)

    def read_reply(self, job, decision, revision):
        """Read only an exact current answer, without expiry cleanup.

        Current means at this SELECT's snapshot. Accepted answers outlive the
        original question expiry; later revisions or host corrections supersede
        them. All other valid lookups disclose the same unavailable result.
        """
        self._identity(job, decision, revision)
        row = self.connection.execute(
            """SELECT job, decision, revision, state, reply FROM questions
            WHERE job=? AND decision=? ORDER BY revision DESC LIMIT 1""",
            (job, decision)).fetchone()
        if row is None or row["revision"] != revision or row["state"] != "answered":
            return {"state": "unavailable", "grants_authorization": False}
        return dict(row, grants_authorization=False)

    def reply(self, job, decision, revision, reply):
        """Accept only current, pending, unexpired replies; same reply is idempotent.

        Even an identical reply is late after expiry or after a newer revision.
        A reply never changes job state or authorizes any external operation.
        """
        self._identity(job, decision, revision)
        _text(reply, "reply", 2000)
        with self._transaction():
            now = self._now()
            self._expire(now)
            row = self._row(job, decision, revision)
            if revision != self._current(job, decision):
                raise InboxError("stale revision")
            if now >= row["expires"]:
                raise InboxError("late reply")
            if row["state"] == "answered" and row["reply"] == reply:
                return row
            if row["state"] != "pending":
                raise InboxError("question is " + row["state"])
            self.connection.execute(
                "UPDATE questions SET state='answered', reply=? WHERE job=? AND decision=? AND revision=?",
                (reply, job, decision, revision))
            return self._row(job, decision, revision)

    def cancel(self, job, decision, revision):
        self._identity(job, decision, revision)
        with self._transaction():
            self._expire(self._now())
            row = self._row(job, decision, revision)
            if revision != self._current(job, decision):
                raise InboxError("stale revision")
            if row["state"] == "cancelled":
                return row
            if row["state"] != "pending":
                raise InboxError("question is " + row["state"])
            self.connection.execute(
                "UPDATE questions SET state='cancelled' WHERE job=? AND decision=? AND revision=?",
                (job, decision, revision))
            return self._row(job, decision, revision)

    def expire(self):
        with self._transaction():
            return self._expire(self._now())

    def current(self, job, decision, revision=None):
        """Read live state; an explicitly supplied obsolete revision is refused.

        Historical read() is intentionally separate from this consumption API.
        """
        _text(job, "job", 128)
        _text(decision, "decision", 128)
        if revision is not None:
            self._identity(job, decision, revision)
        with self._transaction():
            self._expire(self._now())
            latest = self._current(job, decision)
            if latest is None:
                raise InboxError("unknown job or decision")
            if revision is not None and revision != latest:
                raise InboxError("stale revision")
            row = self._row(job, decision, latest)
            row["current"] = True
            row["grants_authorization"] = False
            return row

    def pending(self, job):
        """List up to 1000 current live questions for one explicit job."""
        _text(job, "job", 128)
        with self._transaction():
            self._expire(self._now())
            rows = self.connection.execute(
                """SELECT q.* FROM questions q WHERE job=? AND state='pending'
                AND revision=(SELECT MAX(revision) FROM questions n
                    WHERE n.job=q.job AND n.decision=q.decision)
                ORDER BY decision LIMIT 1001""", (job,)).fetchall()
            if len(rows) > 1000:
                raise InboxError("too many pending questions; read a specific decision")
            return [dict(row) for row in rows]

    def purge(self, job):
        """Delete an entire retired job, including history. Never reuse its ID."""
        _text(job, "job", 128)
        with self._transaction():
            return self.connection.execute(
                "DELETE FROM questions WHERE job=?", (job,)).rowcount

    @staticmethod
    def to_json(row):
        return json.dumps(row, sort_keys=True)
