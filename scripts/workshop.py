"""Run the upstream idea workshop once with the locally authenticated Codex CLI."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

from researchclaw.hitl.workshops.idea import IdeaWorkshop


class SubscriptionChat:
    def __init__(self, out):
        self.out = out

    def chat(self, messages):
        cli = shutil.which("codex")
        if not cli:
            raise RuntimeError("Codex CLI unavailable")
        env = {k: v for k, v in os.environ.items()
               if k not in {"OPENAI_API_KEY", "CODEX_API_KEY", "OPENAI_BASE_URL"}}
        status = subprocess.run([cli, "login", "status"], env=env, capture_output=True,
                                text=True, timeout=15)
        if status.returncode or "logged in using chatgpt" not in (status.stdout + status.stderr).lower():
            raise RuntimeError("An active ChatGPT login is required")
        prompt = "\n\n".join(m["content"] for m in messages)
        prompt += ("\nUse only the supplied evidence. Do not use tools. Answer in Chinese. "
                   "Output exactly two items as valid JSON with only title, description, baselines, keywords. "
                   "Do not report measured results, scores or approvals.")
        (self.out / "prompt.txt").write_text(prompt, encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            reply = Path(tmp) / "reply.txt"
            args = [cli, "exec", "--ignore-user-config", "--ephemeral", "--skip-git-repo-check",
                    "--sandbox", "read-only", "-c", 'model_provider="openai"',
                    "-c", 'model_reasoning_effort="low"', "--color", "never",
                    "-o", str(reply), "-"]
            started = time.monotonic()
            proc = subprocess.run(args, input=prompt, cwd=tmp, env=env, capture_output=True,
                                  encoding="utf-8", errors="replace", timeout=150)
            (self.out / "call.json").write_text(json.dumps({
                "returncode": proc.returncode, "seconds": round(time.monotonic()-started, 3),
                "auth": "ChatGPT", "messages": len(messages)
            }, indent=2), encoding="utf-8")
            if proc.returncode or not reply.exists():
                # Keep raw CLI diagnostics locally. Publish only reviewed failure summaries.
                private = Path(".local")
                private.mkdir(exist_ok=True)
                (private / (self.out.name + "-codex.stderr")).write_text(proc.stderr, encoding="utf-8")
                raise RuntimeError(f"Codex returned {proc.returncode}, see local diagnostics")
            raw = reply.read_text(encoding="utf-8").strip()
        (self.out / "reply.txt").write_text(raw, encoding="utf-8")
        ideas = json.loads(raw)
        fields = {"title", "description", "baselines", "keywords"}
        if (not isinstance(ideas, list) or len(ideas) != 2 or
                any(not isinstance(x, dict) or set(x) != fields or not x["title"] or not x["description"]
                    for x in ideas)):
            raise ValueError("Unexpected response shape")
        return raw


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    workshop = IdeaWorkshop(args.output, llm_client=SubscriptionChat(args.output))
    ideas = workshop.brainstorm(Path("docs/evidence-brief.md").read_text(encoding="utf-8"), num_ideas=2)
    if len(ideas) != 2 or any(x.human_approved for x in ideas):
        raise SystemExit("Upstream workshop returned no validated pair of ideas")
    workshop.save()
    print("Saved 2 AI proposals. Human approvals: 0.")

