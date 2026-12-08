import json
import os
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import threading
import unittest

from intent_sift import Inbox, InboxError


class InboxTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "private" / "inbox.sqlite3"
        self.now = 1000.0
        self.inbox = Inbox(self.path, clock=lambda: self.now)
        self.addCleanup(self.inbox.close)

    def create(self, **changes):
        args = dict(job="job", decision="format", revision=1, question="Which format?", ttl=60)
        args.update(changes)
        return self.inbox.create(**args)

    def test_two_connections_and_persistent_reply(self):
        self.create()
        with Inbox(self.path, clock=lambda: self.now) as other:
            self.assertEqual(other.read("job", "format", 1)["state"], "pending")
            other.reply("job", "format", 1, "PDF")
        self.assertEqual(self.inbox.read("job", "format", 1)["reply"], "PDF")

    def test_read_reply_exact_current_answer_and_lifetime(self):
        self.create(ttl=1)
        reply = "  PDF\nwith exact spacing  "
        self.inbox.reply("job", "format", 1, reply)
        self.now += 2
        expected = dict(job="job", decision="format", revision=1,
                        state="answered", reply=reply, grants_authorization=False)
        self.assertEqual(self.inbox.read_reply("job", "format", 1), expected)
        self.create(revision=2)
        self.inbox.reply("job", "format", 2, "HTML")
        self.assertEqual(self.inbox.read_reply("job", "format", 1),
                         {"state": "unavailable", "grants_authorization": False})
        self.assertEqual(self.inbox.read_reply("job", "format", 2)["reply"], "HTML")

    def test_read_reply_is_one_select_even_for_aged_pending(self):
        self.create()
        self.create(decision="expired")
        self.create(decision="cancelled")
        self.inbox.cancel("job", "cancelled", 1)
        self.now += 60
        self.inbox.expire()
        self.create(decision="aged", ttl=1)
        self.create(decision="pending")
        self.now += 2
        connection = self.inbox.connection
        before = self.path.read_bytes()
        changes = connection.total_changes
        statements = []
        connection.set_trace_callback(statements.append)
        # Deny transactions, writes, PRAGMAs and functions as well as cleanup.
        connection.set_authorizer(lambda action, *args: sqlite3.SQLITE_OK
                                  if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ)
                                  else sqlite3.SQLITE_DENY)
        self.inbox.clock = lambda: self.fail("pure read must not consult the clock")
        identities = (("job", "format", 1), ("job", "expired", 1),
                      ("job", "pending", 1),
                      ("job", "cancelled", 1), ("job", "aged", 1),
                      ("other", "aged", 1), ("job", "unknown", 1),
                      ("job", "aged", 2))
        try:
            for identity in identities:
                self.assertEqual(self.inbox.read_reply(*identity),
                                 {"state": "unavailable", "grants_authorization": False})
        finally:
            connection.set_trace_callback(None)
        self.assertEqual(len(statements), len(identities))
        self.assertTrue(all(s.lstrip().startswith("SELECT ") for s in statements))
        self.assertEqual(connection.total_changes, changes)
        # Compare committed DB bytes without lifting the SELECT-only authorizer
        # or depending on authorizer removal behavior in Apple Python 3.9.
        self.assertEqual(self.path.read_bytes(), before)

    def test_read_reply_rejects_invalid_identity(self):
        for revision in (None, True, False, 0, -1, 1.0, "1", 2 ** 63):
            with self.subTest(revision=revision), self.assertRaises(ValueError):
                self.inbox.read_reply("job", "format", revision)
        for identity in (("", "format", 1), ("job", " ", 1)):
            with self.assertRaises(ValueError):
                self.inbox.read_reply(*identity)

    def test_separate_process_can_reply(self):
        self.create()
        script = ("import sys; from intent_sift import Inbox; "
                  "box=Inbox(sys.argv[1], clock=lambda:1001); "
                  "box.reply('job','format',1,'PDF'); box.close()")
        completed = subprocess.run([sys.executable, "-B", "-c", script, str(self.path)],
                                   cwd=str(Path(__file__).resolve().parents[1]),
                                   capture_output=True, text=True, timeout=10)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(self.inbox.read("job", "format", 1)["reply"], "PDF")

    def test_create_dedup_does_not_extend_expiry_or_reset_reply(self):
        first = self.create()
        self.now += 5
        self.assertEqual(self.create(ttl=600), first)
        self.inbox.reply("job", "format", 1, "PDF")
        self.assertEqual(self.create()["state"], "answered")
        with self.assertRaises(InboxError):
            self.create(question="Changed question?")

    def test_same_reply_idempotent_conflicting_reply_rejected(self):
        self.create()
        first = self.inbox.reply("job", "format", 1, "PDF")
        self.assertEqual(self.inbox.reply("job", "format", 1, "PDF"), first)
        with self.assertRaises(InboxError):
            self.inbox.reply("job", "format", 1, "HTML")
        self.assertEqual(self.inbox.read("job", "format", 1)["reply"], "PDF")

    def test_concurrent_different_replies_have_one_winner(self):
        self.create()
        ready = threading.Barrier(2, timeout=5)

        def reply(answer):
            with Inbox(self.path, clock=lambda: 1001) as other:
                ready.wait()
                try:
                    return "accepted", other.reply("job", "format", 1, answer)
                except InboxError as error:
                    return "rejected", str(error)

        with ThreadPoolExecutor(max_workers=2) as writers:
            futures = [writers.submit(reply, answer) for answer in ("PDF", "HTML")]
            outcomes = [future.result(timeout=10) for future in futures]

        self.assertCountEqual([status for status, _ in outcomes], ["accepted", "rejected"])
        winner = next(row for status, row in outcomes if status == "accepted")
        self.assertIn(winner["reply"], ("PDF", "HTML"))
        self.assertEqual(winner["state"], "answered")
        self.assertEqual(next(error for status, error in outcomes if status == "rejected"),
                         "question is answered")
        self.assertEqual(self.inbox.read("job", "format", 1), winner)

    def test_mismatched_job_decision_and_revision(self):
        self.create()
        for identity in (("other", "format", 1), ("job", "other", 1), ("job", "format", 2)):
            with self.assertRaises(InboxError):
                self.inbox.reply(*identity, "PDF")
        self.assertEqual(self.inbox.read("job", "format", 1)["state"], "pending")
        self.assertEqual(self.create(job="other")["state"], "pending")

    def test_supersede_and_stale_reply(self):
        self.create()
        self.create(revision=2, question="Updated format?")
        self.assertEqual(self.inbox.read("job", "format", 1)["state"], "superseded")
        with self.assertRaises(InboxError):
            self.inbox.reply("job", "format", 1, "PDF")
        with self.assertRaises(InboxError):
            self.create()
        self.assertEqual(self.inbox.reply("job", "format", 2, "HTML")["state"], "answered")

    def test_answered_revision_cannot_be_reused_after_new_question(self):
        self.create()
        self.inbox.reply("job", "format", 1, "PDF")
        self.create(revision=2)
        with self.assertRaises(InboxError):
            self.inbox.reply("job", "format", 1, "PDF")

    def test_cancel_is_terminal_and_idempotent(self):
        self.create()
        cancelled = self.inbox.cancel("job", "format", 1)
        self.assertEqual(cancelled["state"], "cancelled")
        self.assertEqual(self.inbox.cancel("job", "format", 1), cancelled)
        with self.assertRaises(InboxError):
            self.inbox.reply("job", "format", 1, "PDF")
        self.assertEqual(self.create()["state"], "cancelled")

    def test_cancel_cannot_erase_answer(self):
        self.create()
        self.inbox.reply("job", "format", 1, "PDF")
        with self.assertRaises(InboxError):
            self.inbox.cancel("job", "format", 1)

    def test_expiry_boundary_and_late_reply(self):
        self.create()
        self.now = 1060
        with self.assertRaises(InboxError):
            self.inbox.reply("job", "format", 1, "PDF")
        self.assertEqual(self.inbox.read("job", "format", 1)["state"], "expired")
        self.assertEqual(self.create()["state"], "expired")

    def test_expire_operation_and_no_reopening(self):
        self.create(ttl=1)
        self.now += 2
        self.assertEqual(self.inbox.expire(), 1)
        self.assertEqual(self.inbox.expire(), 0)
        with self.assertRaises(InboxError):
            self.inbox.cancel("job", "format", 1)
        self.assertEqual(self.create(revision=2)["state"], "pending")

    def test_even_identical_answer_is_late_after_expiry(self):
        self.create(ttl=1)
        self.inbox.reply("job", "format", 1, "PDF")
        self.now += 1
        with self.assertRaises(InboxError):
            self.inbox.reply("job", "format", 1, "PDF")

    def test_private_permissions_and_json(self):
        self.assertEqual(stat.S_IMODE(os.stat(self.path).st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(os.stat(self.path.parent).st_mode), 0o700)
        row = self.create()
        self.assertEqual(json.loads(Inbox.to_json(row)), row)

    def test_all_new_ancestors_are_private_under_permissive_umask(self):
        existing = Path(self.directory.name) / "existing"
        existing.mkdir(mode=0o755)
        existing.chmod(0o755)
        path = existing / "first" / "second" / "third" / "inbox.sqlite3"
        # Isolate the process-wide umask from this process and other tests.
        script = """
import json
import os
from pathlib import Path
import stat
import sys
from intent_sift import Inbox

os.umask(0)
path = Path(sys.argv[1])
with Inbox(path) as inbox:
    inbox.create('job', 'format', 1, 'Which format?')
paths = [path, path.parent, path.parent.parent, path.parent.parent.parent,
         path.parent.parent.parent.parent]
print(json.dumps([stat.S_IMODE(item.stat().st_mode) for item in paths]))
"""
        completed = subprocess.run([sys.executable, "-B", "-c", script, str(path)],
                                   cwd=str(Path(__file__).resolve().parents[1]),
                                   capture_output=True, text=True, timeout=10)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(json.loads(completed.stdout),
                         [0o600, 0o700, 0o700, 0o700, 0o755])

    def test_invalid_inputs(self):
        for ttl in (0, -1, float("inf"), float("nan"), True, "60", Inbox.MAX_TTL + 1):
            with self.assertRaises(ValueError):
                self.create(ttl=ttl)
        for revision in (0, -1, True, "1", 2 ** 64):
            with self.assertRaises(ValueError):
                self.create(revision=revision)
        for changes in ({"job": ""}, {"decision": " "}, {"question": ""}):
            with self.assertRaises(ValueError):
                self.create(**changes)


if __name__ == "__main__":
    unittest.main()
