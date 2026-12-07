"""Check the *upstream* ACP client on Windows with project-local npm tools."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

from researchclaw.config import load_config
from researchclaw.llm.acp_client import ACPClient

parser = argparse.ArgumentParser()
parser.add_argument("output", type=Path)
args = parser.parse_args()
args.output.mkdir(parents=True, exist_ok=False)
tmp = (Path(".local/acp-sessions") / args.output.name).resolve()
tmp.mkdir(parents=True, exist_ok=False)
bin_dir = Path(".local/acp-tools/node_modules/.bin").resolve()
codex = shutil.which("codex")
if not codex or not (bin_dir / "acpx.cmd").is_file():
    raise SystemExit("Local acpx or Codex CLI unavailable")
for key in ("CODEX_API_KEY", "OPENAI_API_KEY", "OPENAI_BASE_URL"):
    os.environ.pop(key, None)
auth = subprocess.run([codex, "login", "status"], capture_output=True, text=True, timeout=15)
if auth.returncode or "logged in using chatgpt" not in (auth.stdout + auth.stderr).lower():
    raise SystemExit("ChatGPT login required")
os.environ["CODEX_PATH"] = codex
os.environ["PATH"] = str(bin_dir) + os.pathsep + os.environ["PATH"]
client = ACPClient.from_rc_config(load_config("workbench/config/config.researchclaw.yaml"))
client.config.cwd = str(tmp)
client.config.session_name = "spectrum-" + args.output.name
client.config.timeout_sec = 60
client._MAX_RECONNECT_ATTEMPTS = 0
report = {"transport": "researchclaw.llm.acp_client.ACPClient", "preflight": False,
          "reply_verified": False}
started = time.monotonic()
try:
    ok, detail = client.preflight()
    report["preflight"] = ok
    if not ok:
        (tmp / "preflight-diagnostics.txt").write_text(detail, encoding="utf-8")
        raise SystemExit("ACP preflight failed; inspect ignored local diagnostics")
    prompt = ("Within each independent record we compare two layouts using overlapping windows. "
              "For the paired bootstrap resample RECORD or WINDOW? Reply with only the correct "
              "uppercase word. Do not use tools.")
    reply = client.chat([{"role": "user", "content": prompt}]).content.strip()
    (tmp / "reply.txt").write_text(reply, encoding="utf-8")
    report["reply_verified"] = reply == "RECORD"
    if report["reply_verified"]:
        report["reply"] = reply
    else:
        raise SystemExit("ACP returned an unexpected reply")
finally:
    client.close()
    report["seconds"] = round(time.monotonic() - started, 3)
    (args.output / "probe.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report))
