#!/usr/bin/env python3
"""Private routing state for owner-only WeChat -> Muse side-chat tasks.

This helper never prints owner IDs or context tokens. It reads the claimed
WeChat batch directly, stores the reply context in a 0600 state file, and
performs the final iLink send itself so the token does not need to be copied
through agent-visible command arguments after registration.
"""
import argparse
import contextlib
import fcntl
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import time
import uuid

DEFAULT_TIMEOUT_SECS = 900


def _path_env(name, default):
    return pathlib.Path(os.environ.get(name) or default).expanduser()


def data_dir():
    return _path_env("ILINK_DATA_DIR", pathlib.Path.home() / "wechat-ilink-data")


def state_dir():
    return _path_env(
        "ILINK_HOOK_STATE_DIR",
        os.environ.get("ILINK_HOOK_STATE") or pathlib.Path.home() / "hooks/state",
    )


def state_file():
    return state_dir() / "sidechat-routing.json"


def owner_file():
    return data_dir() / "owner.json"


def client_path():
    # Default: repo-root ilink.py relative to examples/muse-hook/.
    return _path_env("ILINK_CLIENT", pathlib.Path(__file__).resolve().parents[2] / "ilink.py")


def python_path():
    return os.environ.get("ILINK_PYTHON") or sys.executable


def entry_chat_id():
    return os.environ.get("ILINK_ENTRY_CHAT_ID") or ""


def entry_name():
    return os.environ.get("ILINK_ENTRY_CHAT_NAME") or "微信私聊"


def now():
    return int(time.time())


def default_state():
    return {
        "version": 1,
        "selected": {"chat_id": entry_chat_id(), "name": entry_name(), "kind": "entry"},
        "pending_choice": None,
        "tasks": {},
        "message_index": {},
    }


@contextlib.contextmanager
def locked_state():
    state_dir().mkdir(parents=True, exist_ok=True)
    lock_path = state_dir() / "sidechat-routing.lock"
    with open(lock_path, "a+", encoding="utf-8") as lock:
        os.chmod(lock_path, 0o600)
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        sf = state_file()
        if sf.exists():
            state = json.loads(sf.read_text(encoding="utf-8"))
        else:
            state = default_state()
        yield state
        tmp = sf.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
        os.chmod(tmp, 0o600)
        tmp.replace(sf)
        os.chmod(sf, 0o600)
        fcntl.flock(lock.fileno(), fcntl.LOCK_UN)


def public_task(task):
    return {k: v for k, v in task.items() if k not in {"sender_id", "context_token"}}


def owner_ids():
    data = json.loads(owner_file().read_text(encoding="utf-8"))
    return data.get("owner_id"), set(data.get("owner_ids") or [])


def send_wechat(task, text, key_suffix=""):
    env = dict(os.environ)
    env["ILINK_DATA_DIR"] = str(data_dir())
    key = "route-" + task["correlation_id"] + key_suffix
    result = subprocess.run(
        [python_path(), str(client_path()), "send", task["sender_id"], task["context_token"], "-", "--key", key],
        input=text,
        text=True,
        capture_output=True,
        env=env,
        timeout=120,
    )
    output = (result.stdout or "") + (result.stderr or "")
    if result.returncode != 0 and "SEND_ALREADY_SENT" not in output:
        raise RuntimeError("iLink send failed without exposing reply context")
    return "already_sent" if "SEND_ALREADY_SENT" in output else "sent"


def cmd_status(_args):
    with locked_state() as state:
        choice = state.get("pending_choice")
        if choice and choice.get("expires_at", 0) <= now():
            state["pending_choice"] = None
        print(json.dumps({
            "selected": state["selected"],
            "pending_choice": state.get("pending_choice"),
            "open_tasks": [public_task(t) for t in state["tasks"].values() if t["status"] not in {"sent", "failed"}],
        }, ensure_ascii=False))


def cmd_select(args):
    with locked_state() as state:
        state["selected"] = {
            "chat_id": args.chat_id,
            "name": args.name,
            "kind": "entry" if args.chat_id == entry_chat_id() else "side_chat",
        }
        state["pending_choice"] = None
        print(json.dumps({"selected": state["selected"]}, ensure_ascii=False))


def cmd_set_choice(args):
    candidates = json.loads(args.candidates_json)
    with locked_state() as state:
        state["pending_choice"] = {
            "candidates": candidates,
            "expires_at": now() + args.ttl_secs,
            "created_at": now(),
        }
        print(json.dumps({"pending_choice": state["pending_choice"]}, ensure_ascii=False))


def cmd_clear_choice(_args):
    with locked_state() as state:
        state["pending_choice"] = None
        print(json.dumps({"pending_choice": None}, ensure_ascii=False))


def cmd_register(args):
    batch = json.loads(pathlib.Path(args.processing_file).read_text(encoding="utf-8"))
    msgs = batch.get("msgs") or []
    if not msgs:
        raise SystemExit("empty batch")
    primary_owner, allowlisted = owner_ids()
    sender = msgs[0].get("from_user_id")
    if sender != primary_owner:
        print(json.dumps({"route": False, "reason": "not_primary_owner", "allowlisted": sender in allowlisted}, ensure_ascii=False))
        return
    if any(m.get("from_user_id") != sender for m in msgs):
        raise SystemExit("mixed senders in batch")
    message_ids = [str(m.get("message_id")) for m in msgs if m.get("message_id")]
    if not message_ids:
        raise SystemExit("batch has no message_id")
    with locked_state() as state:
        existing = None
        for mid in message_ids:
            cid = state["message_index"].get(mid)
            if cid:
                existing = state["tasks"].get(cid)
                break
        if existing:
            print(json.dumps({"route": True, "duplicate": True, "task": public_task(existing)}, ensure_ascii=False))
            return
        correlation = str(uuid.uuid4())
        task = {
            "correlation_id": correlation,
            "status": "prepared",
            "target_chat_id": args.target_chat_id,
            "target_name": args.target_name,
            "message_ids": message_ids,
            "sender_id": sender,
            "context_token": msgs[-1].get("context_token"),
            "created_at": now(),
            "deadline_at": now() + args.timeout_secs,
            "baseline_turn_id": args.baseline_turn_id or None,
            "baseline_sequence": args.baseline_sequence,
            "accepted_task_id": None,
            "timeout_notified": False,
            "reply_sha256": None,
            "kind": getattr(args, "kind", "message"),
            "requested_name": getattr(args, "requested_name", "") or None,
        }
        if not task["context_token"]:
            raise SystemExit("batch has no context_token")
        state["tasks"][correlation] = task
        for mid in message_ids:
            state["message_index"][mid] = correlation
        print(json.dumps({"route": True, "duplicate": False, "task": public_task(task)}, ensure_ascii=False))


def cmd_mark_dispatched(args):
    with locked_state() as state:
        task = state["tasks"][args.correlation]
        if task["status"] == "prepared":
            task["status"] = "dispatched"
            task["accepted_task_id"] = args.accepted_task_id
            task["dispatched_at"] = now()
        print(json.dumps({"task": public_task(task)}, ensure_ascii=False))


def cmd_get(args):
    with locked_state() as state:
        task = state["tasks"].get(args.correlation)
        print(json.dumps({"task": public_task(task) if task else None}, ensure_ascii=False))


def strip_echo(reply):
    """Drop the visible echo block from a side-chat reply before WeChat send.

    The target chat's visible reply starts with a quote block echoing the
    user's WeChat message (``> **你（微信）**：...``), optionally followed
    by image attachment lines (``![...](sandbox://...)``) and blank lines.
    That echo is for the Muse client only; WeChat gets the answer body.
    Replies without a leading quote block pass through unchanged.
    """
    lines = reply.split("\n")
    if not lines or not lines[0].startswith("> "):
        return reply
    i = 0
    while i < len(lines) and (
        lines[i].startswith("> ")
        or lines[i].strip() == ""
        or (lines[i].startswith("![") and "](sandbox://" in lines[i])
    ):
        i += 1
    return "\n".join(lines[i:]).strip()


def cmd_complete_and_send(args):
    reply = strip_echo(sys.stdin.read().strip())
    if not reply:
        raise SystemExit("empty reply after stripping echo block")
    with locked_state() as state:
        task = state["tasks"][args.correlation]
        if task["status"] == "sent":
            print(json.dumps({"status": "already_sent", "task": public_task(task)}, ensure_ascii=False))
            return
        text = f"【旁聊：{task['target_name']}】\n{reply}"
        result = send_wechat(task, text)
        task["status"] = "sent"
        task["sent_at"] = now()
        task["reply_sha256"] = hashlib.sha256(reply.encode()).hexdigest()
        print(json.dumps({"status": result, "task": public_task(task)}, ensure_ascii=False))


def cmd_complete_command(args):
    text = sys.stdin.read().strip()
    if not text:
        raise SystemExit("empty confirmation")
    with locked_state() as state:
        task = state["tasks"][args.correlation]
        if task["status"] == "sent":
            print(json.dumps({"status": "already_sent", "selected": state["selected"], "task": public_task(task)}, ensure_ascii=False))
            return
        state["selected"] = {
            "chat_id": args.chat_id,
            "name": args.name,
            "kind": "entry" if args.chat_id == entry_chat_id() else "side_chat",
        }
        state["pending_choice"] = None
        task["target_chat_id"] = args.chat_id
        task["target_name"] = args.name
        result = send_wechat(task, text)
        task["status"] = "sent"
        task["sent_at"] = now()
        print(json.dumps({"status": result, "selected": state["selected"], "task": public_task(task)}, ensure_ascii=False))


def cmd_notify(args):
    text = sys.stdin.read().strip()
    if not text:
        raise SystemExit("empty notice")
    with locked_state() as state:
        task = state["tasks"][args.correlation]
        field = "timeout_notified" if args.kind == "timeout" else "failure_notified"
        if task.get(field) or task["status"] == "sent":
            print(json.dumps({"status": "already_notified", "task": public_task(task)}, ensure_ascii=False))
            return
        result = send_wechat(task, f"【旁聊：{task['target_name']}】\n{text}", key_suffix="-" + args.kind)
        task[field] = True
        if args.kind == "failure":
            task["status"] = "failed"
        print(json.dumps({"status": result, "task": public_task(task)}, ensure_ascii=False))


def cmd_overdue(_args):
    with locked_state() as state:
        tasks = [
            public_task(t) for t in state["tasks"].values()
            if t["status"] in {"prepared", "dispatched"} and t["deadline_at"] <= now() and not t.get("timeout_notified")
        ]
        print(json.dumps({"overdue": tasks}, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status").set_defaults(func=cmd_status)
    p = sub.add_parser("select"); p.add_argument("--chat-id", required=True); p.add_argument("--name", required=True); p.set_defaults(func=cmd_select)
    p = sub.add_parser("set-choice"); p.add_argument("--candidates-json", required=True); p.add_argument("--ttl-secs", type=int, default=600); p.set_defaults(func=cmd_set_choice)
    sub.add_parser("clear-choice").set_defaults(func=cmd_clear_choice)
    p = sub.add_parser("register")
    p.add_argument("--processing-file", required=True)
    p.add_argument("--target-chat-id", required=True)
    p.add_argument("--target-name", required=True)
    p.add_argument("--baseline-turn-id", default="")
    p.add_argument("--baseline-sequence", type=int, default=0)
    p.add_argument("--timeout-secs", type=int, default=DEFAULT_TIMEOUT_SECS)
    p.add_argument("--kind", choices=["message", "create"], default="message")
    p.add_argument("--requested-name", default="")
    p.set_defaults(func=cmd_register)
    p = sub.add_parser("mark-dispatched"); p.add_argument("--correlation", required=True); p.add_argument("--accepted-task-id", required=True); p.set_defaults(func=cmd_mark_dispatched)
    p = sub.add_parser("get"); p.add_argument("--correlation", required=True); p.set_defaults(func=cmd_get)
    p = sub.add_parser("complete-and-send"); p.add_argument("--correlation", required=True); p.set_defaults(func=cmd_complete_and_send)
    p = sub.add_parser("complete-command"); p.add_argument("--correlation", required=True); p.add_argument("--chat-id", required=True); p.add_argument("--name", required=True); p.set_defaults(func=cmd_complete_command)
    p = sub.add_parser("notify"); p.add_argument("--correlation", required=True); p.add_argument("--kind", choices=["timeout", "failure"], required=True); p.set_defaults(func=cmd_notify)
    sub.add_parser("overdue").set_defaults(func=cmd_overdue)
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
