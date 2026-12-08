"""Human-launched, dedicated-bot sidecar. No MCP imports or credential loading.

Bot API reference: https://core.telegram.org/bots/api#sendmessage and #getupdates.
A database is bound to one bot/job/chat/sender/sharing mode; use one local host.
"""
import fcntl
import hashlib
import http.client
import json
import os
import re
import time
from contextlib import contextmanager
from urllib.parse import urlencode

from .inbox import InboxError
from .local import identifier


class RelayError(ValueError):
    """Safe to display; never includes transport exception details."""


def private_id(value):
    value = str(value)
    if not re.fullmatch(r"[1-9][0-9]{0,15}", value):
        raise RelayError("A positive private chat/user ID is required.")
    return int(value)


def read_reference(inbox, job, reference, revision=None):
    """Human-only local lookup; mapping and live state share one transaction."""
    job = identifier(job)
    if not isinstance(reference, str) or not re.fullmatch(r"[0-9a-f]{20}", reference):
        raise InboxError("invalid reference")
    with inbox._transaction():
        rows = inbox.connection.execute(
            "SELECT decision,revision FROM telegram_delivery WHERE job=? AND reference=? LIMIT 2",
            (job, reference)).fetchall()
        if len(rows) != 1 or (revision is not None and revision != rows[0]["revision"]):
            raise InboxError("unavailable reference")
        row = inbox.current(job, rows[0]["decision"], rows[0]["revision"])
        if row["state"] != "pending":
            raise InboxError("unavailable reference")
        return row


class TelegramTransport:
    """Fixed HTTPS origin, no redirects/proxies, bounded response and socket waits."""

    def __init__(self, token):
        if not isinstance(token, str) or not re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]{20,200}", token):
            raise RelayError("Telegram token missing or invalid.")
        self._token = token
        self.identity = hashlib.sha256(token.encode()).hexdigest()

    def _call(self, method, payload, timeout):
        connection = http.client.HTTPSConnection("api.telegram.org", timeout=timeout)
        try:
            body = urlencode(payload).encode("ascii")
            connection.request("POST", "/bot" + self._token + "/" + method, body,
                               {"Content-Type": "application/x-www-form-urlencoded"})
            response = connection.getresponse()
            raw = response.read(1024 * 1024 + 1)
            if response.status != 200 or len(raw) > 1024 * 1024:
                raise RelayError("Telegram request failed.")
            data = json.loads(raw)
            if not isinstance(data, dict) or data.get("ok") is not True:
                raise RelayError("Telegram request failed.")
            return data["result"]
        except Exception:
            raise RelayError("Telegram request failed; no automatic send retry.") from None
        finally:
            connection.close()

    def send(self, chat, text):
        return self._call("sendMessage", {"chat_id": chat, "text": text,
                          "protect_content": "true"}, 10)

    def updates(self, offset, timeout):
        return self._call("getUpdates", {"offset": offset, "timeout": timeout,
                          "limit": 100, "allowed_updates": '["message"]'}, timeout + 5)


@contextmanager
def _exclusive(path):
    fd = os.open(str(path) + ".telegram.lock",
                 os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        os.fchmod(fd, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RelayError("Another relay cycle is active.") from None
        yield
    finally:
        os.close(fd)


class Relay:
    def __init__(self, inbox, transport, job, chat, sender, share_question=False):
        self.inbox, self.transport = inbox, transport
        self.job = identifier(job)
        self.chat, self.sender = private_id(chat), private_id(sender)
        if type(share_question) is not bool or not isinstance(transport.identity, str):
            raise RelayError("Invalid relay configuration.")
        self.share = share_question

    def _setup(self):
        db = self.inbox.connection
        with self.inbox._transaction():
            db.execute("""CREATE TABLE IF NOT EXISTS telegram_channel (
                singleton INTEGER PRIMARY KEY CHECK(singleton=1), identity TEXT NOT NULL,
                job TEXT NOT NULL, chat INTEGER NOT NULL, sender INTEGER NOT NULL,
                share INTEGER NOT NULL, next_update INTEGER NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS telegram_delivery (
                job TEXT NOT NULL, decision TEXT NOT NULL, revision INTEGER NOT NULL,
                reference TEXT NOT NULL, state TEXT NOT NULL, message INTEGER,
                accepted_sender INTEGER, accepted_chat INTEGER, accepted_message INTEGER,
                PRIMARY KEY(job, decision, revision))""")
            expected = (self.transport.identity, self.job, self.chat, self.sender, int(self.share))
            row = db.execute("SELECT identity,job,chat,sender,share FROM telegram_channel").fetchone()
            if row is None:
                db.execute("INSERT INTO telegram_channel VALUES (1,?,?,?,?,?,0)", expected)
            elif tuple(row) != expected:
                raise RelayError("Database is bound to different relay settings.")

    def cycle(self, poll_timeout=0):
        if type(poll_timeout) is not int or not 0 <= poll_timeout <= 20:
            raise RelayError("Polling timeout must be between zero and twenty seconds.")
        with _exclusive(self.inbox.path):
            self._setup()
            return self._cycle(poll_timeout)

    def _cycle(self, poll_timeout):
        db = self.inbox.connection
        stats = {"sent": 0, "accepted": 0, "uncertain": 0}
        for row in self.inbox.pending(self.job):
            key = (self.job, row["decision"], row["revision"])
            reference = hashlib.sha256(os.urandom(32)).hexdigest()[:20]
            # Durable claim BEFORE network I/O. A crash in any following step
            # leaves a non-retriable sending/unknown entry.
            with self.inbox._transaction():
                inserted = db.execute("INSERT OR IGNORE INTO telegram_delivery "
                                      "(job,decision,revision,reference,state) VALUES (?,?,?,?,'sending')",
                                      (*key, reference)).rowcount
            if not inserted:
                continue
            text = (row["question"] + "\nReply to this message with a short clarification."
                    if self.share else "IntentSift pending local reference: " + reference +
                    "\nRead locally; reply here or in the local inbox. Question text sharing is disabled.")
            try:
                delivered = self.transport.send(self.chat, text)
                message = delivered["message_id"]
                if (type(message) is not int or message <= 0 or
                        delivered["chat"]["id"] != self.chat or
                        delivered["chat"]["type"] != "private"):
                    raise RelayError("Invalid delivery receipt.")
            except Exception:
                with self.inbox._transaction():
                    db.execute("UPDATE telegram_delivery SET state='unknown' "
                               "WHERE job=? AND decision=? AND revision=?", key)
                stats["uncertain"] += 1
                continue
            with self.inbox._transaction():
                db.execute("UPDATE telegram_delivery SET state='sent',message=? "
                           "WHERE job=? AND decision=? AND revision=?", (message, *key))
            stats["sent"] += 1
        offset = db.execute("SELECT next_update FROM telegram_channel").fetchone()[0]
        try:
            updates = self.transport.updates(offset, poll_timeout)
            if (not isinstance(updates, list) or len(updates) > 100 or
                    any(not isinstance(u, dict) or type(u.get("update_id")) is not int or
                        not 0 <= u["update_id"] < 2**63 - 1 for u in updates)):
                raise RelayError("Invalid update response.")
        except Exception:
            raise RelayError("Telegram polling failed; delivery state preserved.") from None
        for update in sorted(updates, key=lambda u: u["update_id"]):
            if update["update_id"] < offset:
                continue
            accepted = self._receive(update)
            with self.inbox._transaction():
                offset = update["update_id"] + 1
                db.execute("UPDATE telegram_channel SET next_update=?", (offset,))
            stats["accepted"] += int(accepted)
        stats["uncertain"] = db.execute(
            "SELECT COUNT(*) FROM telegram_delivery WHERE state IN ('sending','unknown')"
        ).fetchone()[0]
        return stats

    def _receive(self, update):
        message = update.get("message")
        if not isinstance(message, dict):
            return False
        chat, sender = message.get("chat", {}), message.get("from", {})
        target = message.get("reply_to_message", {})
        if not all(isinstance(v, dict) for v in (chat, sender, target)):
            return False
        if (chat.get("type") != "private" or chat.get("id") != self.chat or
                sender.get("id") != self.sender or sender.get("is_bot") is not False or
                type(target.get("message_id")) is not int or
                type(message.get("message_id")) is not int or message["message_id"] <= 0 or
                not isinstance(message.get("text"), str)):
            return False
        db = self.inbox.connection
        row = db.execute("SELECT * FROM telegram_delivery WHERE job=? AND message=? "
                         "AND state='sent'", (self.job, target["message_id"])).fetchone()
        if row is None:
            return False
        try:
            with self.inbox._transaction():
                # Inbox owns revision, cancellation and expiry checks. Record
                # acceptance and its authenticated receipt in the same commit.
                self.inbox.reply(self.job, row["decision"], row["revision"], message["text"])
                db.execute("UPDATE telegram_delivery SET state='accepted',accepted_sender=?,"
                           "accepted_chat=?,accepted_message=? WHERE job=? AND decision=? AND revision=?",
                           (self.sender, self.chat, message["message_id"], self.job,
                            row["decision"], row["revision"]))
        except (InboxError, ValueError):
            return False
        return True


def run(inbox, args):
    """Only the human CLI calls this function and reads the private environment."""
    transport = TelegramTransport(os.environ.get("INTENT_SIFT_TELEGRAM_TOKEN"))
    relay = Relay(inbox, transport, args.job, args.chat_id, args.sender_id, args.share_question)
    while True:
        result = relay.cycle(20 if args.loop else 0)
        if not args.loop:
            return result
        time.sleep(args.interval)
