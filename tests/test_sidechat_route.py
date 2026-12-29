import importlib.util
import io
import json
import os
import pathlib
import sys
import tempfile
import types
import unittest
from contextlib import redirect_stdout
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "sidechat_route", ROOT / "examples/muse-hook/sidechat_route.py"
)
route = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(route)


class SidechatRouteTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = pathlib.Path(self.tmp.name)
        self.data = base / "data"
        self.state = base / "state"
        self.data.mkdir()
        (self.data / "owner.json").write_text(
            json.dumps({"owner_id": "owner-1", "owner_ids": ["owner-1", "other-1"]})
        )
        self.env = mock.patch.dict(os.environ, {
            "ILINK_DATA_DIR": str(self.data),
            "ILINK_HOOK_STATE_DIR": str(self.state),
            "ILINK_ENTRY_CHAT_ID": "entry-1",
            "ILINK_ENTRY_CHAT_NAME": "微信私聊",
        })
        self.env.start()
        self.batch = base / "processing.json"

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def write_batch(self, sender="owner-1", mid="m1"):
        self.batch.write_text(json.dumps({"msgs": [{
            "from_user_id": sender, "message_id": mid, "context_token": "ctx-fake",
        }]}))

    def call(self, func, **kw):
        buf = io.StringIO()
        with redirect_stdout(buf):
            func(types.SimpleNamespace(**kw))
        return json.loads(buf.getvalue())

    def register(self, **kw):
        args = dict(processing_file=str(self.batch), target_chat_id="side-1",
                    target_name="测试旁聊", baseline_turn_id="", baseline_sequence=0,
                    timeout_secs=900, kind="message", requested_name="")
        args.update(kw)
        return self.call(route.cmd_register, **args)

    def test_non_owner_not_routed(self):
        self.write_batch(sender="other-1")
        out = self.register()
        self.assertFalse(out["route"])
        self.assertTrue(out["allowlisted"])

    def test_register_duplicate_suppressed(self):
        self.write_batch()
        first = self.register()
        second = self.register()
        self.assertFalse(first["duplicate"])
        self.assertTrue(second["duplicate"])
        self.assertEqual(first["task"]["correlation_id"],
                         second["task"]["correlation_id"])
        self.assertNotIn("context_token", first["task"])
        self.assertNotIn("sender_id", first["task"])

    def test_select_and_status(self):
        self.call(route.cmd_select, chat_id="side-9", name="九号")
        status = self.call(route.cmd_status)
        self.assertEqual(status["selected"]["chat_id"], "side-9")
        self.assertEqual(status["selected"]["kind"], "side_chat")
        self.call(route.cmd_select, chat_id="entry-1", name="微信私聊")
        status = self.call(route.cmd_status)
        self.assertEqual(status["selected"]["kind"], "entry")

    def test_pending_choice_expiry(self):
        self.call(route.cmd_set_choice,
                  candidates_json=json.dumps([{"chat_id": "a", "name": "同名"}]),
                  ttl_secs=-1)
        status = self.call(route.cmd_status)
        self.assertIsNone(status["pending_choice"])

    def test_complete_and_send_once(self):
        self.write_batch()
        cid = self.register()["task"]["correlation_id"]
        sent = []
        with mock.patch.object(route, "send_wechat",
                               side_effect=lambda t, text, key_suffix="": sent.append(text) or "sent"), \
             mock.patch.object(sys, "stdin", io.StringIO("青杉")):
            out = self.call(route.cmd_complete_and_send, correlation=cid)
        self.assertEqual(out["status"], "sent")
        self.assertEqual(sent, ["【旁聊：测试旁聊】\n青杉"])
        with mock.patch.object(route, "send_wechat") as again, \
             mock.patch.object(sys, "stdin", io.StringIO("青杉")):
            out = self.call(route.cmd_complete_and_send, correlation=cid)
        self.assertEqual(out["status"], "already_sent")
        again.assert_not_called()

    def test_complete_command_selects_new_chat(self):
        self.write_batch()
        cid = self.register(kind="create", requested_name="新旁聊",
                            target_chat_id="entry-1",
                            target_name="微信私聊")["task"]["correlation_id"]
        with mock.patch.object(route, "send_wechat", return_value="sent"), \
             mock.patch.object(sys, "stdin", io.StringIO("已新建并选中")):
            out = self.call(route.cmd_complete_command, correlation=cid,
                            chat_id="side-new", name="新旁聊")
        self.assertEqual(out["selected"]["chat_id"], "side-new")
        self.assertEqual(self.call(route.cmd_status)["open_tasks"], [])

    def test_strip_echo_quote_and_answer(self):
        reply = "> **你（微信）**：本地代号是什么\n\n青杉"
        self.assertEqual(route.strip_echo(reply), "青杉")

    def test_strip_echo_multiline_quote_and_media(self):
        reply = ("> **你（微信）**：[图片]\n> 第二行\n"
                 "![图片](sandbox://workspace/media/a.jpg)\n\n这是图里的内容。")
        self.assertEqual(route.strip_echo(reply), "这是图里的内容。")

    def test_strip_echo_no_quote_unchanged(self):
        self.assertEqual(route.strip_echo("青杉\n\n> 引用在正文里"),
                         "青杉\n\n> 引用在正文里")

    def test_complete_and_send_echo_only_errors(self):
        self.write_batch()
        cid = self.register()["task"]["correlation_id"]
        with mock.patch.object(route, "send_wechat") as send, \
             mock.patch.object(sys, "stdin",
                               io.StringIO("> **你（微信）**：只有回显")):
            with self.assertRaises(SystemExit):
                route.cmd_complete_and_send(types.SimpleNamespace(correlation=cid))
        send.assert_not_called()

    def test_overdue(self):
        self.write_batch()
        self.register(timeout_secs=-1)
        out = self.call(route.cmd_overdue)
        self.assertEqual(len(out["overdue"]), 1)


if __name__ == "__main__":
    unittest.main()
