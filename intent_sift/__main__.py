"""Human-only local inbox entry point. stdout is one JSON result, never logs."""
import argparse
import json
import sqlite3
import sys

from .inbox import Inbox
from .local import database_path, identifier


def main(argv=None):
    parser = argparse.ArgumentParser(description="IntentSift human local inbox (Python 3.9+)")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("list", "read", "reply", "purge"):
        command = commands.add_parser(name)
        command.add_argument("--job", required=True, type=identifier)
        if name in ("read", "reply"):
            selector = command.add_mutually_exclusive_group(required=True) if name == "read" else command
            selector.add_argument("--decision", required=name == "reply", type=identifier)
            if name == "read":
                selector.add_argument("--reference", help="Exact Telegram local reference (20 lowercase hex characters)")
            command.add_argument("--revision", type=int, required=name == "reply")
        if name == "reply":
            command.add_argument("--text", required=True, help="Short clarification, never credentials")
        if name == "purge":
            command.add_argument("--confirm", required=True, choices=["retire-job"],
                                 help="Delete all job rows; never reuse the job identifier")
    telegram = commands.add_parser("telegram", help="Human opt-in dedicated Telegram sidecar")
    telegram.add_argument("--job", required=True, type=identifier)
    telegram.add_argument("--dedicated-bot", required=True, action="store_true",
                          help="Confirm this bot is dedicated to this database/job, with no other poller")
    telegram.add_argument("--chat-id", required=True)
    telegram.add_argument("--sender-id", required=True)
    telegram.add_argument("--share-question", action="store_true",
                          help="Explicitly allow sending the short question text")
    telegram.add_argument("--loop", action="store_true", help="Poll until Ctrl-C")
    telegram.add_argument("--interval", type=int, choices=range(1, 61), default=5,
                          metavar="1..60", help="Seconds between bounded polling cycles")
    args = parser.parse_args(argv)
    try:
        with Inbox(database_path()) as inbox:
            if args.command == "telegram":
                from .telegram import run
                result = run(inbox, args)
            elif args.command == "list":
                result = {"job": args.job, "pending": inbox.pending(args.job)}
            elif args.command == "read":
                if args.reference is not None:
                    from .telegram import read_reference
                    result = read_reference(inbox, args.job, args.reference, args.revision)
                else:
                    result = inbox.current(args.job, args.decision, args.revision)
            elif args.command == "reply":
                result = inbox.reply(args.job, args.decision, args.revision, args.text)
            else:
                result = {"deleted": inbox.purge(args.job), "job_retired": True}
        print(json.dumps(result, sort_keys=True, allow_nan=False))
        return 0
    except KeyboardInterrupt:
        return 0
    except (ValueError, OSError, sqlite3.Error):
        # Never echo OS paths, question contents or supplied answers on failure.
        print("Inbox operation refused; check job, current revision and local storage.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
