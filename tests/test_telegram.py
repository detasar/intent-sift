"""Synthetic-only Telegram checks: no environment credentials or network calls."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from intent_sift import Inbox
from intent_sift.telegram import Relay, RelayError, TelegramTransport

ROOT = Path(__file__).resolve().parents[1]


def update(number=1, chat=11, sender=22, target=101, text="HTML"):
    return {"update_id": number, "message": {
        "message_id": 200 + number, "chat": {"id": chat, "type": "private"},
        "from": {"id": sender, "is_bot": False}, "text": text,
        "reply_to_message": {"message_id": target}}}


class FakeTransport:
    identity = "synthetic-dedicated-bot"

    def __init__(self):
        self.sent, self.incoming, self.offsets = [], [], []
        self.fail = False

    def send(self, chat, text):
        self.sent.append((chat, text))
        if self.fail:
            raise RuntimeError("synthetic secret and message must stay private")
        return {"message_id": 100 + len(self.sent), "chat": {"id": chat, "type": "private"}}

    def updates(self, offset, timeout):
        self.offsets.append(offset)
        return self.incoming


class TelegramTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "private" / "inbox.sqlite3"
        self.now = 1000
        self.inbox = Inbox(self.path, clock=lambda: self.now)
        self.addCleanup(self.inbox.close)
        self.inbox.create("job", "format", 1, "PDF or HTML?", ttl=60)
        self.fake = FakeTransport()

    def relay(self, inbox=None, **kwargs):
        return Relay(inbox or self.inbox, self.fake, "job", 11, 22, **kwargs)

    def test_reference_default_and_persistent_correlated_reply(self):
        relay = self.relay()
        self.assertEqual(relay.cycle()["sent"], 1)
        self.assertNotIn("PDF or HTML?", self.fake.sent[0][1])
        self.assertNotIn("format", self.fake.sent[0][1])
        self.fake.incoming = [update()]
        with Inbox(self.path, clock=lambda: self.now) as restarted:
            self.assertEqual(self.relay(restarted).cycle()["accepted"], 1)
        self.assertEqual(len(self.fake.sent), 1)
        result = self.inbox.current("job", "format")
        self.assertEqual(result["reply"], "HTML")
        self.assertFalse(result["grants_authorization"])
        receipt = dict(self.inbox.connection.execute("SELECT * FROM telegram_delivery").fetchone())
        self.assertEqual((receipt["revision"], receipt["accepted_chat"],
                          receipt["accepted_sender"], receipt["accepted_message"]), (1, 11, 22, 201))
        self.assertEqual(relay.cycle()["accepted"], 0)
        self.assertEqual(self.fake.offsets[-1], 2)

    def test_explicit_short_question_sharing(self):
        self.relay(share_question=True).cycle()
        self.assertTrue(self.fake.sent[0][1].startswith("PDF or HTML?\n"))
        self.assertLess(len(self.fake.sent[0][1]), 350)
        with self.assertRaises(RelayError):
            self.relay().cycle()

    def test_human_reference_lookup_is_scoped_current_and_private(self):
        # Real CLI clock and a synthetic private database, never a live channel.
        path = Path(self.temp.name) / "lookup.sqlite3"
        environment = dict(os.environ, INTENT_SIFT_DB=str(path))
        environment.pop("INTENT_SIFT_TELEGRAM_TOKEN", None)

        def cli(*args):
            return subprocess.run([sys.executable, "-B", "-m", "intent_sift", "read", *args],
                                  cwd=ROOT, env=environment, capture_output=True,
                                  text=True, timeout=10)

        def refused(*args):
            result = cli(*args)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertEqual(result.stdout, "")
            self.assertEqual(result.stderr.strip(),
                             "Inbox operation refused; check job, current revision and local storage.")

        with Inbox(path) as inbox:
            fake = FakeTransport()
            relay = Relay(inbox, fake, "job", 11, 22)
            for decision, revision, question in (("format", 3, "PDF or HTML?"),
                                                  ("language", 1, "Which language?")):
                inbox.create("job", decision, revision, question)
            self.assertEqual(relay.cycle()["sent"], 2)
            # Observe the actual delivered reference, without querying its mapping.
            references = [text.splitlines()[0].split(": ", 1)[1] for _, text in fake.sent]
            for _, text in fake.sent:
                for private in ("PDF or HTML?", "Which language?", "format", "language", "job"):
                    self.assertNotIn(private, text)
            reference = references[0]  # pending() orders by decision
            self.assertRegex(reference, r"\A[0-9a-f]{20}\Z")
            result = cli("--job", " JOB ", "--reference", reference)
            self.assertEqual(result.returncode, 0, result.stderr)
            row = json.loads(result.stdout)
            self.assertEqual(row, inbox.current("job", "format", 3))
            self.assertEqual((row["question"], row["revision"]), ("PDF or HTML?", 3))
            self.assertFalse(row["grants_authorization"])
            guarded = cli("--job", "job", "--reference", reference, "--revision", "3")
            self.assertEqual(guarded.returncode, 0, guarded.stderr)
            self.assertEqual(json.loads(guarded.stdout), row)
            self.assertEqual(json.loads(cli("--job", "job", "--decision", "format",
                                           "--revision", "3").stdout), row)
            inbox.create("other", "format", 3, "Other job question?")
            refused("--job", "other", "--reference", reference)
            refused("--job", "job", "--reference", reference, "--revision", "1")
            for invalid in ("f" * 20, "", "A" * 20, "0" * 19, "0" * 21,
                            reference + "\n", "０" * 20, "' OR 1=1 --"):
                refused("--job", "job", "--reference", invalid)
            for selectors in ([], ["--reference"],
                              ["--reference", reference, "--decision", "format"]):
                invalid = cli("--job", "job", *selectors)
                self.assertEqual(invalid.returncode, 2)
                self.assertEqual(invalid.stdout, "")
                self.assertNotIn(reference, invalid.stderr)
                self.assertNotIn("PDF or HTML?", invalid.stderr)
            # Another process advances the revision after the notification.
            writer = subprocess.run([sys.executable, "-B", "-c",
                                     "import sys; from intent_sift import Inbox; "
                                     "box=Inbox(sys.argv[1]); "
                                     "box.create('job','format',4,'New choice?'); box.close()",
                                     str(path)], cwd=ROOT, capture_output=True, text=True, timeout=10)
            self.assertEqual(writer.returncode, 0, writer.stderr)
            refused("--job", "job", "--reference", reference)
            self.assertEqual(inbox.current("job", "format")["state"], "pending")

            # Even a live pending row cannot disambiguate a duplicate delivery reference.
            collision = references[1]
            inbox.connection.execute("UPDATE telegram_delivery SET reference=? WHERE decision=?",
                                     (collision, "format"))
            refused("--job", "job", "--reference", collision)
            relay.cycle()  # Deliver the replacement format revision before terminal cases.
            for terminal in ("expired", "cancelled", "answered"):
                with self.subTest(terminal=terminal):
                    inbox.create("job", terminal, 1, "Terminal private question?")
                    relay.cycle()
                    observed = fake.sent[-1][1].splitlines()[0].split(": ", 1)[1]
                    if terminal == "expired":
                        inbox.connection.execute("UPDATE questions SET expires=0 WHERE decision=?",
                                                 (terminal,))
                    elif terminal == "cancelled":
                        inbox.cancel("job", terminal, 1)
                    else:
                        inbox.reply("job", terminal, 1, "Synthetic answer")
                    refused("--job", "job", "--reference", observed)

        # No relay setup/migration is attempted when the local database lacks its tables.
        environment["INTENT_SIFT_DB"] = str(Path(self.temp.name) / "no-relay.sqlite3")
        refused("--job", "job", "--reference", reference)
        with Inbox(environment["INTENT_SIFT_DB"]) as inbox:
            self.assertIsNone(inbox.connection.execute(
                "SELECT name FROM sqlite_master WHERE name LIKE 'telegram_%'").fetchone())

    def test_wrong_identity_message_group_and_cross_job(self):
        relay = self.relay()
        relay.cycle()
        self.inbox.create("other", "format", 1, "Other question?")
        messages = [update(1, chat=99), update(2, sender=99), update(3, target=99)]
        group = update(4)
        group["message"]["chat"]["type"] = "group"
        messages.append(group)
        bot = update(5)
        bot["message"]["from"]["is_bot"] = True
        messages.append(bot)
        self.fake.incoming = messages
        self.assertEqual(relay.cycle()["accepted"], 0)
        self.assertEqual(self.inbox.current("job", "format")["state"], "pending")
        self.assertEqual(self.inbox.current("other", "format")["state"], "pending")
        self.fake.incoming = [update(6)]
        self.assertEqual(relay.cycle()["accepted"], 1)
        self.assertEqual(self.inbox.current("other", "format")["state"], "pending")
        with self.assertRaises(RelayError):
            Relay(self.inbox, self.fake, "other", 11, 22).cycle()

    def test_obsolete_expired_cancelled_and_divergent_replies(self):
        for terminal in ("obsolete", "expired", "cancelled", "answered"):
            with self.subTest(terminal=terminal):
                path = Path(self.temp.name) / (terminal + ".sqlite3")
                with Inbox(path, clock=lambda: self.now) as inbox:
                    inbox.create("job", "format", 1, "PDF or HTML?", ttl=10)
                    fake = FakeTransport()
                    relay = Relay(inbox, fake, "job", 11, 22)
                    relay.cycle()
                    if terminal == "obsolete":
                        inbox.create("job", "format", 2, "New choice?")
                    elif terminal == "expired":
                        self.now += 10
                    elif terminal == "cancelled":
                        inbox.cancel("job", "format", 1)
                    else:
                        inbox.reply("job", "format", 1, "PDF")
                    fake.incoming = [update()]
                    self.assertEqual(relay.cycle()["accepted"], 0)
                    self.assertNotEqual(inbox.current("job", "format")["reply"], "HTML")

    def test_uncertain_send_and_crash_claim_never_retry(self):
        self.fake.fail = True
        self.assertEqual(self.relay().cycle()["uncertain"], 1)
        self.fake.fail = False
        with Inbox(self.path, clock=lambda: self.now) as restarted:
            self.relay(restarted).cycle()
        self.assertEqual(len(self.fake.sent), 1)
        self.inbox.connection.execute("UPDATE telegram_delivery SET state='sending'")
        self.relay().cycle()
        self.assertEqual(len(self.fake.sent), 1)
        self.fake.incoming = [update()]
        self.assertEqual(self.relay().cycle()["accepted"], 0)

    def test_concurrent_process_cannot_send(self):
        relay = self.relay()
        original = self.fake.send
        def send(chat, text):
            script = '''
import sys
from intent_sift import Inbox
from intent_sift.telegram import Relay, RelayError
class Fake:
    identity = 'synthetic-dedicated-bot'
    def send(self, *args): raise AssertionError('double send')
with Inbox(sys.argv[1], clock=lambda:1000) as box:
    try: Relay(box, Fake(), 'job', 11, 22).cycle()
    except RelayError: print('locked')
'''
            result = subprocess.run([sys.executable, "-B", "-c", script, str(self.path)],
                                    capture_output=True, text=True, timeout=10, cwd=ROOT)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), "locked")
            return original(chat, text)
        self.fake.send = send
        relay.cycle()
        self.assertEqual(len(self.fake.sent), 1)

    def test_offsets_sort_skip_duplicates_and_survive_poll_failure(self):
        relay = self.relay()
        relay.cycle()
        self.fake.incoming = [update(9, sender=99), update(3, sender=99), update(3)]
        self.assertEqual(relay.cycle()["accepted"], 0)
        self.fake.incoming = [update(2), update(8)]
        self.assertEqual(relay.cycle()["accepted"], 0)
        self.assertEqual(self.fake.offsets[-1], 10)
        with patch.object(self.fake, "updates", side_effect=RuntimeError("private detail")):
            with self.assertRaisesRegex(RelayError, "polling failed"):
                relay.cycle()
        self.assertEqual(len(self.fake.sent), 1)

    def test_acceptance_receipt_rolls_back_with_reply(self):
        relay = self.relay()
        relay.cycle()
        # A receipt write failure must not leave an accepted inbox answer.
        self.inbox.connection.execute("""CREATE TRIGGER fail_receipt BEFORE UPDATE ON telegram_delivery
            WHEN NEW.state='accepted' BEGIN SELECT RAISE(ABORT, 'synthetic failure'); END""")
        self.fake.incoming = [update()]
        import sqlite3
        with self.assertRaises(sqlite3.Error):
            relay.cycle()
        self.assertEqual(self.inbox.current("job", "format")["state"], "pending")
        self.inbox.connection.execute("DROP TRIGGER fail_receipt")
        self.assertEqual(relay.cycle()["accepted"], 1)

    def test_fixed_transport_offline_safe_errors_and_no_redirect(self):
        token = "123:" + "synthetic" * 4
        with patch("intent_sift.telegram.http.client.HTTPSConnection") as connection:
            response = connection.return_value.getresponse.return_value
            response.status = 200
            response.read.return_value = b'{"ok":true,"result":[]}'
            transport = TelegramTransport(token)
            self.assertEqual(transport.updates(7, 20), [])
            connection.assert_called_with("api.telegram.org", timeout=25)
            args = connection.return_value.request.call_args.args
            self.assertEqual(args[0], "POST")
            self.assertEqual(args[1], "/bot" + token + "/getUpdates")
            self.assertIn(b"offset=7", args[2])
            response.status = 302
            with self.assertRaises(RelayError) as error:
                transport.send(11, "synthetic private question")
            self.assertNotIn(token, str(error.exception))
            self.assertNotIn("question", str(error.exception))
            self.assertEqual(connection.return_value.request.call_count, 2)
        for token in (None, "https://evil", "123:bad/redirect"):
            with self.assertRaises(RelayError):
                TelegramTransport(token)

    def test_disabled_channel_never_loads_credentials_or_transport(self):
        from intent_sift.__main__ import main
        with patch.dict(os.environ, {"INTENT_SIFT_DB": str(self.path)}), \
                patch("intent_sift.telegram.TelegramTransport", side_effect=AssertionError("disabled")), \
                patch("builtins.print"):
            self.assertEqual(main(["list", "--job", "job"]), 0)
        self.assertIsNone(self.inbox.connection.execute(
            "SELECT name FROM sqlite_master WHERE name='telegram_channel'").fetchone())

    def test_archive_contains_identical_relay_and_is_reproducible(self):
        spec = importlib.util.spec_from_file_location("relay_build", ROOT / "packaging/build.py")
        builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(builder)
        first = builder.build(Path(self.temp.name) / "a")
        second = builder.build(Path(self.temp.name) / "b")
        self.assertEqual(first, second)
        with zipfile.ZipFile(Path(self.temp.name) / "a/intent-sift-plugin.zip") as archive:
            self.assertEqual(archive.read("intent_sift/telegram.py"),
                             (ROOT / "intent_sift/telegram.py").read_bytes())

    def test_two_processes_pending_delivery_independent_work_then_answer_used(self):
        worker_script = '''
import sys, json
from intent_sift import Inbox
with Inbox(sys.argv[1], clock=lambda:1000) as box:
    print('ready', flush=True)
    for line in sys.stdin:
        if line.strip() == 'work':
            print(json.dumps({'safe_work':sum(range(100)), 'state':box.current('job','format')['state']}), flush=True)
        else:
            row = box.current('job','format')
            print(json.dumps({'used':row['reply'], 'authority':row['grants_authorization']}), flush=True)
            break
'''
        relay_script = '''
import sys, json
from intent_sift import Inbox
from intent_sift.telegram import Relay
class Fake:
    identity = 'synthetic-dedicated-bot'
    incoming = []
    def send(self, chat, text):
        self.shared = 'PDF or HTML?' in text
        return {'message_id':101,'chat':{'id':11,'type':'private'}}
    def updates(self, offset, timeout): return self.incoming
with Inbox(sys.argv[1], clock=lambda:1000) as box:
    fake = Fake()
    relay = Relay(box, fake, 'job', 11, 22)
    result = relay.cycle()
    result['shared_question'] = fake.shared
    print(json.dumps(result), flush=True)
    fake.incoming = [json.loads(sys.stdin.readline())]
    print(json.dumps(relay.cycle()), flush=True)
'''
        processes = []
        try:
            for script in (worker_script, relay_script):
                processes.append(subprocess.Popen([sys.executable, "-B", "-u", "-c", script, str(self.path)],
                                                  cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                                  stderr=subprocess.PIPE, text=True))
            worker, relay = processes
            # select bounds every handshake, so regressions cannot hang acceptance.
            import select
            def read(process):
                self.assertTrue(select.select([process.stdout], [], [], 10)[0], "handshake timed out")
                return process.stdout.readline().strip()
            self.assertEqual(read(worker), "ready")
            delivered = json.loads(read(relay))
            self.assertEqual(delivered["sent"], 1)
            self.assertFalse(delivered["shared_question"])
            worker.stdin.write("work\n")
            worker.stdin.flush()
            self.assertEqual(json.loads(read(worker)), {"safe_work": 4950, "state": "pending"})
            self.assertIsNone(worker.poll())
            relay.stdin.write(json.dumps(update()) + "\n")
            relay.stdin.flush()
            self.assertEqual(json.loads(read(relay))["accepted"], 1)
            worker.stdin.write("consume\n")
            worker.stdin.flush()
            self.assertEqual(json.loads(read(worker)), {"used": "HTML", "authority": False})
            for process in processes:
                code = process.wait(timeout=10)
                self.assertEqual(code, 0, process.stderr.read())
        finally:
            for process in processes:
                if process.poll() is None:
                    process.kill()
                    process.wait(timeout=5)
                for stream in (process.stdin, process.stdout, process.stderr):
                    stream.close()


if __name__ == "__main__":
    unittest.main()
