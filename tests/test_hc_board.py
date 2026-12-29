"""Offline regression tests. Never start or address real terminals."""
import json
import os
import runpy
import subprocess
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
board = runpy.run_path(str(ROOT / "bin/hc-board"))
BoardError = board["BoardError"]
LABEL = "pstack.board"


class Core:
    def __init__(self):
        self.docs = {}
        self.terminals = {}
        self.sends = []
        self.conflicts = 0
        self.lock = threading.Lock()
        self.barrier = None

    def add(self, address, name=None, parent=None, group=None):
        self.terminals[address] = {
            "address": address, "name": name, "parent": parent, "state": "live",
            "labels": {LABEL: group} if group else {}, "status": {"state": "working"},
        }

    def __call__(self, method, **params):
        if method == "terminal.get":
            for term in self.terminals.values():
                if params["terminal"] in (term["address"], term["name"]):
                    return deepcopy(term)
            raise BoardError("missing")
        if method == "terminal.list":
            return {"terminals": list(self.terminals.values())}
        if method == "terminal.label":
            self.terminals[params["terminal"]]["labels"].update(params["labels"])
            return {}
        if method == "terminal.send":
            self.sends.append(params)
            return {}
        assert method in ("doc.get", "doc.set"), method
        with self.lock:
            key = params["name"]
            state = self.docs.get(key, {"version": 0, "value": None})
            if method == "doc.set":
                if params["version"] != state["version"]:
                    self.conflicts += 1
                    raise board["Conflict"]()
                self.docs[key] = {"version": state["version"] + 1, "value": deepcopy(params["value"])}
                return {"version": state["version"] + 1}
            snapshot = deepcopy(state)
        if self.barrier and snapshot["version"] == 1:
            self.barrier.wait(timeout=3)
        return snapshot


class BoardTests(unittest.TestCase):
    def setUp(self):
        self.core = Core()
        self.core.add("t1")
        self.room = self.call("t1", "new", "api", "web", "test")
        for addr, name in (("t2", "api"), ("t3", "web"), ("t4", "test")):
            self.core.add(addr, name, "t1", self.room)

    def call(self, who, *args):
        return board["run"](self.core, who, board["parse"](args))

    def test_visibility_and_reply(self):
        self.call("t2", "post", self.room, "末页返回空游标")
        self.call("t3", "reply", self.room, "1", "是 null 吗？")
        self.call("t2", "reply", self.room, "2", "是，见分页测试")
        self.assertEqual(len(self.call("t4", "read", self.room)), 1)
        self.assertEqual(self.call("t3", "read", self.room, "--after", "2"), [
            {"id": 3, "reply": 2, "from": "api", "to": "web", "text": "是，见分页测试"}
        ])
        self.assertEqual(len(self.call("t1", "read", self.room)), 3)
        self.assertFalse(self.core.sends)
        with self.assertRaises(BoardError):
            self.call("t4", "reply", self.room, "2", "hidden")

    def test_three_writers_read_the_same_version(self):
        self.core.barrier = threading.Barrier(3)
        with ThreadPoolExecutor(max_workers=3) as pool:
            list(pool.map(lambda t: self.call(t, "post", self.room, t), ["t2", "t3", "t4"]))
        self.assertGreaterEqual(self.core.conflicts, 2)
        messages = self.call("t1", "read", self.room)
        self.assertEqual([m["id"] for m in messages], [1, 2, 3])
        self.assertEqual({m["text"] for m in messages}, {"t2", "t3", "t4"})

    def test_host_member_and_review_boundaries(self):
        self.core.add("t5", "judge", "t1")
        self.core.add("t6", "other", "t1", self.room)
        self.core.add("t7", "web", "other-host", self.room)
        self.core.add("t8", "api", "t1")
        for actor in ("t5", "t6", "t7", "t8", None):
            with self.subTest(actor=actor), self.assertRaises(BoardError):
                self.call(actor, "read", self.room)
        for actor, args in [
            ("t1", ["post", self.room, "task"]), ("t1", ["new", "web", "web"]),
            ("t1", ["new", "api"]), ("t1", ["close", "herdr-app"]),
            ("t3", ["new", "api", "test"]), ("t3", ["close", self.room]),
            ("t2", ["post", self.room, "--to", "judge", "leak"]),
            ("t2", ["post", self.room, "--to", "api", "loop"]),
            ("t2", ["post", self.room, "--notify", "spam"]),
            ("t2", ["post", self.room, "x" * 401]),
        ]:
            with self.subTest(actor=actor, op=args[0]), self.assertRaises(BoardError):
                self.call(actor, *args)
        self.assertEqual(self.call("t1", "read", self.room), [])
        self.assertFalse(self.core.sends)

    def test_close_after_reassignment(self):
        new = self.call("t1", "new", "api", "web")
        self.core.terminals["t2"]["labels"][LABEL] = new
        with self.assertRaises(BoardError):
            self.call("t2", "post", self.room, "old")
        self.assertEqual(self.call("t3", "post", self.room, "--to", "api", "old", "--notify"),
                         {"posted": 1, "notification": "skipped"})
        self.call("t1", "close", self.room)
        self.assertIsNone(self.core.docs[self.room]["value"])
        self.assertFalse(self.core.terminals["t3"]["labels"][LABEL])
        self.assertEqual(self.call("t2", "read", new), [])
        self.assertFalse(self.core.sends)
        with self.assertRaises(BoardError):
            self.call("t1", "read", self.room)

    def test_notification_only_for_working_peer(self):
        def send():
            return self.call("t2", "post", self.room, "--to", "web", "message body", "--notify")

        for status in ("idle", "done", "blocked", "error", "working"):
            self.core.terminals["t3"]["status"]["state"] = status
            result = send()
            self.assertEqual(result["notification"], "submitted" if status == "working" else "skipped")
        note, = self.core.sends
        self.assertEqual((note["caller"], note["terminal"], note["if"]), ("t2", "t3", "working"))
        self.assertFalse(note.get("force") or note.get("wait"))
        self.assertIn(self.room, note["text"])
        self.assertNotIn("message body", note["text"])
        self.assertEqual(len(self.call("t3", "read", self.room)), 5)

    def test_notification_failure_does_not_repost(self):
        def fail_send(method, **params):
            if method == "terminal.send":
                raise BoardError("timeout")
            return self.core(method, **params)

        args = board["parse"](["post", self.room, "--to", "web", "one", "--notify"])
        result = board["run"](fail_send, "t2", args)
        self.assertEqual(result, {"posted": 1, "notification": "unconfirmed"})
        self.assertEqual(len(self.call("t3", "read", self.room)), 1)

    def test_concurrent_post_prevents_close(self):
        def late_post(method, **params):
            if method == "doc.set":
                self.call("t2", "post", self.room, "late")
            return self.core(method, **params)

        with self.assertRaises(board["Conflict"]):
            board["run"](late_post, "t1", board["parse"](["close", self.room]))
        self.assertEqual(self.call("t3", "read", self.room)[0]["text"], "late")


class PluginTests(unittest.TestCase):
    def test_transport_recognizes_only_version_conflicts(self):
        with patch("subprocess.run") as run:
            for kind, exception in (("conflict", board["Conflict"]), ("unavailable", BoardError)):
                error = {"data": {"kind": kind}, "message": "rejected"}
                run.return_value.stdout = json.dumps({"id": 1, "error": error})
                with self.assertRaises(exception) as raised:
                    board["rpc"]("doc.set", name="psb-test", version=7, value=None)
                self.assertIs(type(raised.exception), exception)
                self.assertEqual(run.call_args.args[0], ["hc", "connect"])
                self.assertEqual(json.loads(run.call_args.kwargs["input"])["params"]["version"], 7)

    def test_host_hook_and_spawn_label(self):
        with tempfile.TemporaryDirectory() as tmp:
            hc = Path(tmp) / "hc"
            hc.write_text("""#!/bin/sh
case "$1" in
  get) if [ "$2" = t1 ]; then echo '{"labels":{"herdr.space":"demo"}}'
       else echo '{"parent":"t1"}'; fi ;;
  run) printf '%s\\n' "$@" ;;
  *) exit 1 ;;
esac
""")
            hc.chmod(0o755)
            env = dict(os.environ, PATH=tmp + os.pathsep + os.environ["PATH"])

            def invoke(terminal, path, *args):
                return subprocess.check_output(
                    [str(ROOT / path), *args], text=True, input="",
                    env=dict(env, HC_TERMINAL_ID=terminal),
                )

            hook = "hooks/herdr-subagent-routing.sh"
            for terminal in ("", "t2"):
                self.assertEqual(json.loads(invoke(terminal, hook)), {})
            text = json.loads(invoke("t1", hook))["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertIn(str(ROOT / "bin/hc-board"), text)
            self.assertNotIn("{{hc_board}}", text)
            self.assertIn("异步交付", text)
            argv = invoke("t1", "bin/hc-spawn", "--name", "api", "--label",
                          "pstack.board=psb-1234567812345678", "--", "agy", "-i", "task").splitlines()
            self.assertIn("pstack.board=psb-1234567812345678", argv)
            self.assertIn("herdr.space=demo", argv)
            self.assertFalse(any(s.startswith("herdr.tab=") for s in argv))
            self.assertEqual(argv[-4:], ["--", "agy", "-i", "task"])


if __name__ == "__main__":
    unittest.main()
