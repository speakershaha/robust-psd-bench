"""Run only the upstream SYNTHESIS stage on supplied, attributed reading notes."""
import argparse
from dataclasses import replace
import os
from pathlib import Path
import shutil
import subprocess

from researchclaw.adapters import AdapterBundle
from researchclaw.config import load_config
from researchclaw.pipeline.executor import execute_stage
from researchclaw.pipeline.stages import Stage, StageStatus

parser = argparse.ArgumentParser()
parser.add_argument("output", type=Path)
parser.add_argument("--cards", type=Path, default=Path("docs/literature.md"))
parser.add_argument("--config", type=Path, default=Path("workbench/config/config.researchclaw.yaml"))
parser.add_argument("--focus", default="the two questions on burst layout and interval coverage",
                    help="which research questions in the supplied notes to synthesize")
args = parser.parse_args()
source = args.cards.read_text(encoding="utf-8")
if not source.strip():
    parser.error("Supply attributed reading notes")
args.output.mkdir(parents=True, exist_ok=False)
bin_dir = Path(".local/acp-tools/node_modules/.bin").resolve()
tool = bin_dir / "acpx.cmd"
codex = shutil.which("codex")
if not codex or not tool.is_file():
    raise SystemExit("Project-local ACP tools and Codex are required")
for key in ("CODEX_API_KEY", "OPENAI_API_KEY", "OPENAI_BASE_URL"):
    os.environ.pop(key, None)
auth = subprocess.run([codex, "login", "status"], capture_output=True, text=True, timeout=15)
if auth.returncode or "logged in using chatgpt" not in (auth.stdout + auth.stderr).lower():
    raise SystemExit("ChatGPT login required")
os.environ["CODEX_PATH"] = codex
os.environ["PATH"] = str(bin_dir) + os.pathsep + os.environ["PATH"]
cwd = (Path(".local/acp-sessions") / args.output.name).resolve()
cwd.mkdir(parents=True, exist_ok=False)
config = load_config(args.config)
if config.llm.provider != "acp" or config.llm.acp.agent != "codex":
    parser.error("This entry point supports only the Codex ACP backend")
session = "spectrum-" + args.output.name
acp = replace(config.llm.acp, cwd=str(cwd), session_name=session, timeout_sec=90,
              acpx_command=str(tool))
config = replace(config, llm=replace(config.llm, acp=acp), prompts=replace(config.prompts,
    extra_prompts=(("synthesis", "Use Chinese. Use only the supplied published evidence. "
                    f"Discuss only {args.focus}. "
                    "Cite the evidence by author and section. Include the literal label AI-S7. "
                    "Write fewer than 350 Chinese characters. No results, ratings or approvals."),)))
# Stage 7 requires cards/. Supply our reading notes; Stage 6 was not run.
cards = args.output / "stage-06" / "cards"
cards.mkdir(parents=True)
(cards / "project-reading-notes.md").write_text(source, encoding="utf-8")
try:
    result = execute_stage(Stage.SYNTHESIS, run_dir=args.output, run_id=args.output.name,
                           config=config, adapters=AdapterBundle(), auto_approve_gates=False)
    draft = args.output / "stage-07" / "synthesis.md"
    if result.status != StageStatus.DONE or not draft.exists() or "AI-S7" not in draft.read_text(encoding="utf-8"):
        raise SystemExit("Stage did not produce the requested model-backed draft; inspect artifacts")
    print("Upstream SYNTHESIS completed; draft has requested response marker")
finally:
    # acpx 0.23 treats TTL=0 as unbounded; close only this allocated session on every exit.
    subprocess.run([str(tool), "--cwd", str(cwd), "codex", "sessions", "close", session],
                   capture_output=True, timeout=20)
