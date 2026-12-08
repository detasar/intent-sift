"""Offline process-level checks; fixtures are invented and contain no user data."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import select
import subprocess
import sys
import tempfile
import unittest
import zipfile

from intent_sift import Inbox, InboxError
from intent_sift.local import identifier

ROOT = Path(__file__).resolve().parents[1]


class Peer:
    def __init__(self, cwd, db, argv=None):
        self.env = dict(os.environ, INTENT_SIFT_DB=str(db), PYTHONDONTWRITEBYTECODE="1")
        self.env.pop("PYTHONPATH", None)
        self.cwd = Path(cwd)
        self.process = subprocess.Popen(argv or [sys.executable, "-B", "-m", "intent_sift.mcp_server"],
                                        cwd=str(cwd), env=self.env, stdin=subprocess.PIPE,
                                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0)
        self.serial = 0

    def receive(self):
        # Read one byte at a time so OS readiness cannot be hidden by buffering.
        result = bytearray()
        while not result.endswith(b"\n"):
            if not select.select([self.process.stdout], [], [], 5)[0]:
                raise AssertionError("MCP subprocess did not respond within five seconds")
            value = self.process.stdout.read(1)
            if not value:
                raise AssertionError("MCP subprocess closed stdout")
            result.extend(value)
        return json.loads(result)

    def raw(self, content):
        self.process.stdin.write(content)
        self.process.stdin.flush()
        return self.receive()

    def request(self, method, params=None):
        self.serial += 1
        result = self.raw((json.dumps({"jsonrpc": "2.0", "id": self.serial,
                                      "method": method, "params": params or {}}) + "\n").encode())
        if result.get("id") != self.serial:
            raise AssertionError("wrong response identity")
        return result

    def start(self, version="2025-11-25"):
        response = self.request("initialize", {"protocolVersion": version,
            "capabilities": {}, "clientInfo": {"name": "synthetic-peer", "version": "1"},
            "_meta": {"synthetic/client": "offline-peer"}})
        self.process.stdin.write(b'{"jsonrpc":"2.0","method":"notifications/initialized","params":{"_meta":{}}}\n')
        self.process.stdin.flush()
        return response["result"]

    def tool(self, name, **arguments):
        return self.request("tools/call", {"name": name, "arguments": arguments,
                                           "_meta": {"synthetic/request": self.serial}})["result"]

    def value(self, name, **arguments):
        result = self.tool(name, **arguments)
        if result["isError"]:
            raise AssertionError(result)
        return json.loads(result["content"][0]["text"])

    def cli(self, *args, success=True):
        result = subprocess.run([sys.executable, "-B", "-m", "intent_sift", *args],
                                cwd=str(self.cwd), env=self.env, capture_output=True,
                                text=True, timeout=5)
        if success:
            if result.returncode != 0:
                raise AssertionError(result.stderr)
            return json.loads(result.stdout)
        if result.returncode != 2 or result.stdout:
            raise AssertionError("refused CLI operation must return 2 without stdout")
        return result

    def close(self):
        self.process.stdin.close()
        try:
            self.process.wait(timeout=5)
        finally:
            if self.process.poll() is None:
                self.process.kill()
                self.process.wait(timeout=5)
        stderr = self.process.stderr.read()
        self.process.stdout.close()
        self.process.stderr.close()
        if self.process.returncode != 0:
            raise AssertionError("MCP must exit cleanly")
        # stderr is the permitted diagnostic stream (the macOS python3 launcher
        # can emit a confstr warning before our module starts). Task data must
        # never be logged there; stdout was parsed as JSON-RPC throughout.
        if b"PDF or HTML?" in stderr or b"HTML with a compact summary" in stderr:
            raise AssertionError("task contents leaked to stderr")


class CurrentInboxTests(unittest.TestCase):
    def test_current_refuses_obsolete_answer_and_pending_list_expires(self):
        with tempfile.TemporaryDirectory() as directory:
            now = [1000]
            with Inbox(Path(directory) / "private" / "inbox.sqlite3", clock=lambda: now[0]) as inbox:
                inbox.create("job", "format", 1, "Which format?")
                inbox.reply("job", "format", 1, "PDF")
                self.assertEqual(inbox.current("job", "format", 1)["reply"], "PDF")
                inbox.create("job", "format", 2, "Corrected format?", ttl=1)
                self.assertEqual(inbox.read("job", "format", 1)["reply"], "PDF")
                with self.assertRaises(InboxError):
                    inbox.current("job", "format", 1)
                self.assertEqual(inbox.current("job", "format")["revision"], 2)
                self.assertEqual(len(inbox.pending("job")), 1)
                now[0] += 1
                self.assertEqual(inbox.pending("job"), [])
                with self.assertRaises(InboxError):
                    inbox.reply("job", "format", 2, "HTML")
                self.assertEqual(inbox.purge("job"), 2)
                with self.assertRaises(InboxError):
                    inbox.current("job", "format")

    def test_safe_normalization(self):
        self.assertEqual(identifier(" Job-ONE_2 "), "job-one_2")
        for value in ("../job", "https://example.invalid", "a/b", "$(id)", "a.b", "é", "a\nb", "x" * 65, None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                identifier(value)


class ProtocolTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.peer = Peer(ROOT, Path(self.temp.name) / "private" / "inbox.sqlite3")
        self.addCleanup(self.temp.cleanup)
        self.addCleanup(self.peer.close)

    def test_native_metadata_discovery_and_call(self):
        p = self.peer
        # Native Codex probes discovery before falling back to standard MCP.
        self.assertEqual(p.request("server/discover")["error"]["code"], -32601)
        p.start()
        metadata = {"synthetic/marker": "metadata-must-not-be-forwarded",
                    "authorization": True, "nested": {"value": [1, None]}}
        discovered = p.request("tools/list", {"_meta": metadata})
        self.assertEqual({t["name"] for t in discovered["result"]["tools"]},
                         {"checkpoint", "enqueue", "status", "read_reply", "cancel"})
        called = p.request("tools/call", {"name": "checkpoint",
                           "arguments": {"observations": []}, "_meta": metadata})
        result = called["result"]
        self.assertFalse(result["isError"])
        self.assertFalse(json.loads(result["content"][0]["text"])["grants_authorization"])
        self.assertNotIn("metadata-must-not-be-forwarded", json.dumps(called))
        self.assertEqual(p.request("ping", {"_meta": metadata})["result"], {})
        # Envelope metadata does not relax either envelope or tool schemas.
        for method, params in (("tools/list", {}), ("ping", {}),
                               ("tools/call", {"name": "checkpoint", "arguments": {"observations": []}})):
            for invalid in (None, False, 1, "metadata", []):
                with self.subTest(method=method, invalid=invalid):
                    self.assertEqual(p.request(method, dict(params, _meta=invalid))["error"]["code"], -32602)
            self.assertEqual(p.request(method, dict(params, _meta={}, unrelated=True))["error"]["code"], -32602)
        self.assertTrue(p.tool("checkpoint", observations=[], _meta={})["isError"])

    def test_initialize_metadata_validation(self):
        p = self.peer
        params = {"protocolVersion": "2025-11-25", "capabilities": {},
                  "clientInfo": {"name": "synthetic-peer", "version": "1"}}
        for invalid in (None, False, 1, "metadata", []):
            self.assertEqual(p.request("initialize", dict(params, _meta=invalid))["error"]["code"], -32602)
        self.assertEqual(p.request("initialize", dict(params, _meta={}, unrelated=True))["error"]["code"], -32602)
        self.assertIn("result", p.request("initialize", dict(params, _meta={})))
        # Invalid notifications get no response and must not mark the server ready.
        for notification_params in ({"_meta": None}, {"_meta": []}, {"_meta": {}, "unrelated": True}, []):
            p.process.stdin.write((json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized",
                                              "params": notification_params}) + "\n").encode())
            self.assertEqual(p.request("tools/list", {"_meta": {}})["error"]["code"], -32000)
        p.process.stdin.write(b'{"jsonrpc":"2.0","method":"notifications/initialized","params":{"_meta":{}}}\n')
        self.assertIn("result", p.request("tools/list", {"_meta": {}}))

    def test_identifier_schema_matches_wire(self):
        p = self.peer
        p.start()
        definitions = {tool["name"]: tool["inputSchema"]
                       for tool in p.request("tools/list")["result"]["tools"]}
        cases = (("job-one", True), ("0", True), ("a_2-b", True), ("x" * 64, True),
                 (" Job-One ", False), ("JOB", False), (" job", False),
                 ("job ", False), ("job\n", False), ("job\r\n", False),
                 ("\tjob", False), ("job\u00a0", False), ("a\nb", False),
                 ("é", False), ("../job", False), ("https://example.invalid", False),
                 ("$(id)", False), ("-job", False), ("", False),
                 ("x" * 65, False), (None, False), (1, False))
        for field in ("job", "decision"):
            for revision, (value, expected) in enumerate(cases, 1):
                with self.subTest(field=field, value=value):
                    arguments = {"job": "schema-job", "decision": "schema-decision",
                                 "revision": revision}
                    arguments[field] = value
                    for name in ("enqueue", "status", "read_reply", "cancel"):
                        schema = definitions[name]["properties"][field]
                        self.assertEqual(schema["type"], "string")
                        # These are all advertised ID constraints, evaluated with
                        # search semantics as JSON Schema pattern requires. No SDK.
                        accepted = (isinstance(value, str)
                                    and schema["minLength"] <= len(value) <= schema["maxLength"]
                                    and re.search(schema["pattern"], value) is not None)
                        self.assertEqual(accepted, expected)
                        supplied = dict(arguments)
                        if name == "enqueue":
                            supplied["question"] = "Synthetic format?"
                        self.assertEqual(p.tool(name, **supplied)["isError"], not accepted)

    def test_malformed_frames_discovery_and_bounded_validation(self):
        p = self.peer
        for raw, code in ((b'not-json\n', -32700), (b'\xff\n', -32700),
                          (b'[]\n', -32600), (b'{"jsonrpc":"2.0","id":true,"method":"ping"}\n', -32600),
                          (b'{"a":1,"a":2}\n', -32700),
                          (b'{"x":NaN}\n', -32700), (b'x' * 65537 + b'\n', -32700)):
            self.assertEqual(p.raw(raw)["error"]["code"], code)
        # CPython may reject this valid JSON at its recursion limit or as a
        # top-level array that is not a JSON-RPC request envelope.
        response = p.raw((b'[' * 2000) + b'0' + (b']' * 2000) + b'\n')
        self.assertIn(response["error"]["code"], (-32700, -32600))
        self.assertIsNone(response["id"])
        self.assertNotIn("result", response)
        self.assertEqual(p.request("tools/list")["error"]["code"], -32000)
        self.assertEqual(p.start("future-version")["protocolVersion"], "2025-11-25")
        tools = p.request("tools/list")["result"]["tools"]
        self.assertEqual({tool["name"] for tool in tools}, {"checkpoint", "enqueue", "status", "read_reply", "cancel"})
        self.assertEqual(p.request("ping")["result"], {})
        self.assertEqual(p.request("unknown")["error"]["code"], -32601)
        self.assertEqual(p.request("tools/call", {"name": "reply"})["error"]["code"], -32602)
        for name, arguments in (("checkpoint", {"observations": [None]}),
                                ("checkpoint", {"observations": [{}] * 33}),
                                ("checkpoint", {"observations": [], "settings": {"url": "x"}}),
                                ("enqueue", {"job": "../x", "decision": "format", "revision": 1, "question": "Q?"}),
                                ("enqueue", {"job": "x", "decision": "format", "revision": True, "question": "Q?"}),
                                ("status", {"job": "job", "decision": "format", "path": "/tmp/other"})):
            self.assertTrue(p.tool(name, **arguments)["isError"])
        # No response to notifications; the next response must belong to ping.
        p.process.stdin.write(b'{"jsonrpc":"2.0","method":"unknown/notification"}\n')
        self.assertEqual(p.request("ping")["result"], {})

    def test_read_reply_wire_contract(self):
        self.peer.start()
        run_read_reply(self, self.peer)

    def test_live_nonblocking_workflow(self):
        run_workflow(self, self.peer, Path(self.temp.name))

    def test_default_database_is_local_and_shared_with_human_cli(self):
        environment = dict(os.environ, HOME=self.temp.name)
        environment.pop("INTENT_SIFT_DB", None)
        environment.pop("PYTHONPATH", None)
        result = subprocess.run([sys.executable, "-B", "-m", "intent_sift", "list", "--job", "synthetic"],
                                cwd=str(ROOT), env=environment, capture_output=True,
                                text=True, timeout=5)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout), {"job": "synthetic", "pending": []})
        path = Path(self.temp.name) / ".intent-sift/inbox.sqlite3"
        self.assertTrue(path.is_file())
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(path.parent.stat().st_mode & 0o777, 0o700)


def run_workflow(test, p, directory):
    initialized = p.start()
    test.assertIn("Same-session", initialized["instructions"])
    checkpoint = p.value("checkpoint", observations=[{
        "key": "format", "summary": "Synthetic report format", "impact": "high",
        "resolution": "user", "question": "PDF or HTML?", "must_wait": True}])
    test.assertEqual(checkpoint["selected_question"], "format")
    test.assertEqual(checkpoint["independent_work"], "proceed")
    test.assertFalse(checkpoint["grants_authorization"])
    pending = p.value("enqueue", job="job-one", decision="format", revision=1,
                      question="PDF or HTML?")
    test.assertEqual(pending["job"], "job-one")
    test.assertEqual(pending["state"], "pending")
    # Execute a real independent step before a separate human process replies.
    progress = directory / "outline.txt"
    subprocess.run([sys.executable, "-B", "-c",
                    "from pathlib import Path; import sys; Path(sys.argv[1]).write_text('Synthetic outline ready')",
                    str(progress)], check=True, timeout=5)
    test.assertEqual(progress.read_text(), "Synthetic outline ready")
    test.assertEqual(p.value("status", job="job-one", decision="format", revision=1)["state"], "pending")
    listed = p.cli("list", "--job", " Job-One ")
    test.assertEqual(len(listed["pending"]), 1)
    test.assertEqual(p.cli("list", "--job", "other")["pending"], [])
    test.assertEqual(p.cli("read", "--job", " Job-One ", "--decision", " FORMAT ")["revision"], 1)
    p.cli("reply", "--job", "other", "--decision", "format", "--revision", "1", "--text", "HTML", success=False)
    answer = "HTML with a compact summary"
    p.cli("reply", "--job", "job-one", "--decision", "format", "--revision", "1", "--text", answer)
    current = p.value("status", job="job-one", decision="format", revision=1)
    test.assertEqual(current["reply"], answer)
    artifact = directory / "decision.json"
    artifact.write_text(json.dumps({"outline": progress.read_text(), "format_answer": current["reply"]}))
    test.assertEqual(json.loads(artifact.read_text())["format_answer"], answer)
    p.cli("reply", "--job", "job-one", "--decision", "format", "--revision", "1", "--text", "PDF", success=False)
    p.value("enqueue", job="job-one", decision="format", revision=2, question="Corrected format?")
    test.assertTrue(p.tool("status", job="job-one", decision="format", revision=1)["isError"])
    p.cli("read", "--job", "job-one", "--decision", "format", "--revision", "1", success=False)
    p.cli("reply", "--job", "job-one", "--decision", "format", "--revision", "1", "--text", answer, success=False)
    p.value("enqueue", job="job-one", decision="format", revision=3, question="New scope format?")
    p.cli("reply", "--job", "job-one", "--decision", "format", "--revision", "2", "--text", "PDF", success=False)
    p.value("cancel", job="job-one", decision="format", revision=3)
    p.cli("reply", "--job", "job-one", "--decision", "format", "--revision", "3", "--text", "PDF", success=False)
    test.assertEqual(p.cli("purge", "--job", "job-one", "--confirm", "retire-job")["deleted"], 3)


def run_read_reply(test, p):
    """Synthetic exact reads through source and extracted package launchers."""
    db = Path(p.env["INTENT_SIFT_DB"])
    with Inbox(db) as fixture:
        fixture.create("pure-read", "pending", 1, "Still pending?", ttl=Inbox.MAX_TTL)
        fixture.clock = lambda: 1000
        for decision in ("answer", "aged", "expired", "cancelled", "old"):
            fixture.create("pure-read", decision, 1, "Synthetic choice?", ttl=1)
        answer = "  HTML\nexact short answer  "
        fixture.reply("pure-read", "answer", 1, answer)
        fixture.reply("pure-read", "old", 1, "obsolete answer must not leak")
        fixture.cancel("pure-read", "cancelled", 1)
        fixture.clock = lambda: 1001
        fixture.expire()
        fixture.create("pure-read", "old", 2, "Revised choice?", ttl=Inbox.MAX_TTL)
        fixture.reply("pure-read", "old", 2, "current different answer")
        fixture.create("pure-read", "aged", 2, "Aged pending?", ttl=1)
        # Leave one row physically pending but long overdue at real server time.
        before = list(fixture.connection.iterdump())
        before_bytes = db.read_bytes()
        changes = fixture.connection.total_changes
        test.assertEqual(p.value("read_reply", job="pure-read", decision="answer", revision=1),
                         dict(job="pure-read", decision="answer", revision=1,
                              state="answered", reply=answer, grants_authorization=False))
        for job, decision, revision in (("wrong", "answer", 1), ("pure-read", "unknown", 1),
                                        ("pure-read", "answer", 2), ("pure-read", "aged", 2),
                                        ("pure-read", "expired", 1), ("pure-read", "cancelled", 1),
                                        ("pure-read", "old", 1), ("pure-read", "pending", 1)):
            test.assertEqual(p.value("read_reply", job=job, decision=decision, revision=revision),
                             {"state": "unavailable", "grants_authorization": False})
        identity = dict(job="pure-read", decision="answer", revision=1)
        for missing in identity:
            arguments = {k: v for k, v in identity.items() if k != missing}
            test.assertTrue(p.tool("read_reply", **arguments)["isError"])
        for revision in (None, True, False, 0, -1, 1.0, "1", 2 ** 63):
            test.assertTrue(p.tool("read_reply", **dict(identity, revision=revision))["isError"])
        for extra in ({"path": "/tmp/other"}, {"reply": "injected"}, {"authorization": True}):
            test.assertTrue(p.tool("read_reply", **dict(identity, **extra))["isError"])
        test.assertEqual(list(fixture.connection.iterdump()), before)
        test.assertEqual(fixture.connection.total_changes, changes)
        test.assertEqual(db.read_bytes(), before_bytes)


def run_pending_checkpoint(test, p):
    """Exercise the actual packaged wire contract without inbox operations."""
    tools = p.request("tools/list")["result"]["tools"]
    checkpoint = next(t for t in tools if t["name"] == "checkpoint")
    schema = checkpoint["inputSchema"]["properties"]["observations"]["items"]
    test.assertEqual(schema["properties"]["awaiting_reply"]["type"], "boolean")
    test.assertFalse(schema["properties"]["awaiting_reply"]["default"])
    test.assertNotIn("awaiting_reply", schema["required"])
    item = dict(key="pending", summary="Synthetic format choice", impact="high",
                resolution="user", question="Which format?")
    original = p.value("checkpoint", observations=[item])
    test.assertEqual(original["selected_question"], "pending")
    test.assertEqual(original, p.value("checkpoint", observations=[dict(item, awaiting_reply=False)]))
    for must_wait in (False, True):
        pending = dict(item, awaiting_reply=True, must_wait=must_wait,
                       delegated_default="PDF")
        result = p.value("checkpoint", observations=[pending, dict(item, key="separate", impact="low")],
                         settings=dict(visibility="high"))
        held, other = result["decisions"]
        test.assertEqual((held["disposition"], held["dependent_action"]), ("hold", "hold"))
        test.assertIsNone(held["question"])
        test.assertIsNone(held["assumption"])
        test.assertFalse(other["visible"])
        test.assertEqual(result["selected_question"], "separate")
        test.assertEqual(result["independent_work"], "proceed")
        test.assertFalse(result["grants_authorization"])
        corrected = dict(pending, resolution="resolved", summary="Explicit PDF correction")
        result = p.value("checkpoint", observations=[corrected])
        test.assertIsNone(result["selected_question"])
        test.assertEqual(result["decisions"][0]["disposition"], "resolved")
        test.assertEqual(result["decisions"][0]["dependent_action"], "hold" if must_wait else "proceed")
        test.assertFalse(result["grants_authorization"])
    for value in (None, 0, 1, "false", [], {}):
        test.assertTrue(p.tool("checkpoint", observations=[dict(item, awaiting_reply=value)])["isError"])
    for resolution in ("context", "local", "research"):
        test.assertTrue(p.tool("checkpoint", observations=[dict(item, awaiting_reply=True,
                                                               resolution=resolution)])["isError"])


class ReleaseTests(unittest.TestCase):
    def test_checkpoint_pending_is_pure_without_an_inbox(self):
        from intent_sift.mcp_server import call
        result = call(None, "checkpoint", dict(observations=[dict(
            key="format", summary="Synthetic choice", impact="high", resolution="user",
            question="Which format?", awaiting_reply=True)]))
        self.assertEqual(result["decisions"][0]["dependent_action"], "hold")
        self.assertIsNone(result["selected_question"])

    def test_both_archives_and_packaged_launcher(self):
        spec = importlib.util.spec_from_file_location("intent_sift_build", ROOT / "packaging/build.py")
        builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(builder)
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            output = directory / "dist"
            first = builder.build(output)
            second = builder.build(output)
            self.assertEqual(first, second)
            canonical = (ROOT / "skills/intent-sift/SKILL.md").read_bytes()
            with zipfile.ZipFile(output / "intent-sift-skill.zip") as archive:
                self.assertEqual(set(archive.namelist()), {"intent-sift/SKILL.md", "intent-sift/LICENSE", "intent-sift/README.md"})
                archive.extractall(directory / "standalone")
            skill = (directory / "standalone/intent-sift/SKILL.md").read_bytes()
            self.assertEqual(skill, canonical)
            self.assertTrue(skill.startswith(b"---\nname: intent-sift\n"))
            self.assertIn(b"Give the useful work and hold the dependent step.", skill)
            self.assertNotIn(b"## Local plugin tools", skill)
            with zipfile.ZipFile(output / "intent-sift-plugin.zip") as archive:
                self.assertEqual(set(archive.namelist()), set(builder.PLUGIN_FILES) | {builder.SKILL})
                archive.extractall(directory / "plugin")
            root = directory / "plugin"
            bundled = (root / builder.SKILL).read_bytes()
            self.assertEqual(bundled, canonical + (ROOT / "packaging/plugin-supplement.md").read_bytes())
            for tool in (b"`checkpoint`", b"`enqueue`", b"`status`", b"`read_reply`", b"`cancel`"):
                self.assertIn(tool, bundled)
            manifest = json.loads((root / "plugin.json").read_text())
            self.assertEqual(manifest["$schema"], "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json")
            mcp = json.loads((root / "mcp.json").read_text())["mcpServers"]["intent-sift"]
            self.assertEqual(mcp["cwd"], "${PLUGIN_ROOT}")
            peer = Peer(root, directory / "private" / "inbox.sqlite3", [mcp["command"], *mcp["args"]])
            try:
                run_workflow(self, peer, directory)
                run_pending_checkpoint(self, peer)
                run_read_reply(self, peer)
                actual_tools = peer.request("tools/list", {"_meta": {}})["result"]["tools"]
                # Standard MCP ToolAnnotations, from actual built-tool discovery.
                definitions = {tool["name"]: tool for tool in actual_tools}
                self.assertEqual(set(definitions), {"checkpoint", "enqueue", "status", "read_reply", "cancel"})
                self.assertEqual(definitions["checkpoint"]["annotations"],
                                 {"readOnlyHint": True, "openWorldHint": False})
                self.assertEqual(definitions["read_reply"]["annotations"],
                                 {"readOnlyHint": True, "openWorldHint": False})
                for name in ("enqueue", "status", "cancel"):
                    self.assertNotIn("annotations", definitions[name])
            finally:
                peer.close()
            market = output / "marketplace"
            catalog = json.loads((market / ".agents/plugins/marketplace.json").read_text())
            entry = catalog["plugins"][0]
            self.assertEqual(entry["policy"]["installation"], "AVAILABLE")
            self.assertEqual(entry["source"]["path"], "./plugins/intent-sift")
            self.assertEqual((market / entry["source"]["path"] / builder.SKILL).read_bytes(), bundled)
            with zipfile.ZipFile(output / "intent-sift-marketplace.zip") as archive:
                self.assertIn(".agents/plugins/marketplace.json", archive.namelist())
                self.assertEqual(archive.read("plugins/intent-sift/mcp.json"), (root / "mcp.json").read_bytes())
            # Inspectable synthetic evidence, no question/reply contents or local paths.
            evidence = {"standalone": "canonical skill only", "plugin": "bundled skill and live packaged stdio",
                        "bundled_skill_sha256": hashlib.sha256(bundled).hexdigest(),
                        "actual_mcp_tools": sorted(t["name"] for t in actual_tools),
                        "native_object_metadata": "initialize, initialized, tools/list, tools/call",
                        "independent_progress_before_reply": True, "exact_answer_consumed": True}
            print("PACKAGE_SMOKE " + json.dumps(evidence, sort_keys=True), flush=True)


if __name__ == "__main__":
    unittest.main()
