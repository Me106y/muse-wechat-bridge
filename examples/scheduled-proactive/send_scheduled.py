#!/usr/bin/env python3
"""Scheduled proactive send to the bound primary WeChat account.

Generic pattern for an opt-in, user-confirmed proactive message:
one short note plus one file, only to the bound primary account,
never mass messaging. See README.md in this directory for the
authorization boundary — this script assumes the user already
confirmed the scope in the main Muse chat.

Safety properties:
- The recipient is resolved from $ILINK_DATA_DIR/owner.json
  (the `owner_id` field) and is never printed or accepted as an
  argument.
- A sent-marker file makes re-runs no-ops (covers manual trial
  sends and scheduler catch-up runs).
- Idempotency keys are `<purpose>-<date>-text` / `-file`, so a
  re-run after a crash cannot deliver twice; the bridge's send
  ledger returns SEND_ALREADY_SENT instead.
- On failure the marker is NOT written and nothing is retried
  blindly; re-running later with the same keys is the recovery.

Usage:
    ILINK_DATA_DIR=/path/to/private/data \
    python3 send_scheduled.py --purpose briefing --date 2026-01-01 \
        --text "one short note" --file /path/to/briefing.pdf \
        --marker-dir /path/to/private/state [--dry-run]
"""
import argparse
import json
import os
import subprocess
import sys

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def resolve_owner(data_dir):
    with open(os.path.join(data_dir, "owner.json"), encoding="utf-8") as f:
        owner = json.load(f)
    owner_id = owner.get("owner_id")
    if not owner_id:
        raise SystemExit("owner.json has no owner_id; bind the owner first")
    return owner_id


def run_send(args, env):
    result = subprocess.run(args, env=env, capture_output=True, text=True,
                            timeout=180)
    output = (result.stdout + result.stderr).strip()
    return result.returncode, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--purpose", required=True,
                        help="short slug naming the confirmed purpose, "
                             "e.g. briefing")
    parser.add_argument("--date", required=True,
                        help="issue date, YYYY-MM-DD; part of the "
                             "idempotency keys and marker name")
    parser.add_argument("--text", required=True, help="one short note")
    parser.add_argument("--file", help="optional file to send after the note")
    parser.add_argument("--marker-dir", required=True,
                        help="private directory holding sent-markers")
    parser.add_argument("--client", default=os.path.join(REPO_ROOT, "ilink.py"),
                        help="path to ilink.py (default: repo root)")
    parser.add_argument("--python", default=sys.executable)
    parser.add_argument("--dry-run", action="store_true",
                        help="print what would happen; send nothing")
    opts = parser.parse_args()

    data_dir = os.environ.get("ILINK_DATA_DIR")
    if not data_dir:
        raise SystemExit("set ILINK_DATA_DIR to the private data directory")

    marker = os.path.join(
        opts.marker_dir, f"{opts.purpose}-sent-{opts.date}.txt")
    if os.path.exists(marker):
        print(f"already sent ({os.path.basename(marker)} exists); skipping")
        return 0

    if opts.file and not os.path.isfile(opts.file):
        raise SystemExit(f"file not found: {opts.file}")

    if opts.dry_run:
        print(f"dry-run: would send note + "
              f"{opts.file or '(no file)'} to the bound primary account "
              f"with keys {opts.purpose}-{opts.date}-text"
              + (f" / {opts.purpose}-{opts.date}-file" if opts.file else "")
              + f", then write {os.path.basename(marker)}")
        return 0

    owner_id = resolve_owner(data_dir)
    env = {**os.environ, "ILINK_DATA_DIR": data_dir}

    sends = [("text", [opts.python, opts.client, "proactive", owner_id,
                       opts.text, "--key", f"{opts.purpose}-{opts.date}-text"])]
    if opts.file:
        sends.append(("file", [opts.python, opts.client, "proactive-file",
                               owner_id, opts.file,
                               "--key", f"{opts.purpose}-{opts.date}-file"]))

    for label, cmd in sends:
        code, output = run_send(cmd, env)
        print(f"{label}: {output.splitlines()[-1] if output else code}")
        if code != 0 or not (output.endswith("PROACTIVE_OK")
                             or "SEND_ALREADY_SENT" in output):
            print("send failed; marker not written. Do not retry blindly — "
                  "re-run later with the same keys, or report the failure.",
                  file=sys.stderr)
            return 1

    os.makedirs(opts.marker_dir, exist_ok=True)
    with open(marker, "w", encoding="utf-8") as f:
        f.write(f"sent {opts.date} purpose={opts.purpose}\n")
    print(f"done; marker written: {os.path.basename(marker)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
