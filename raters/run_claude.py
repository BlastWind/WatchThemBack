"""Run a rater spec's prompts as separate `claude -p` runs: python3 -I raters/run_claude.py <spec> [parallel] [model] [reverse].

Each batch prompt (written by `raters.py prep`) runs as its own non-interactive Claude Code session, so each has its own
web-search allowance (the interactive session's 200 are shared by every subagent). A batch whose output file exists
is skipped, so the script can be re-run after a stop. Each run may read, write and use the web, nothing else (no
shell). A spec may name fewer tools ("tools": "Read,Write") and the output's extension ("ext": "json"): such a run
gets exactly those tools, no user settings or plugins, may read only this repository and write only its own output
folder, and its log is the JSON reply with its tokens and time. Its reply is kept in work/log_rN_bNN.txt beside the prompt. Runs go `parallel` at a time (default 4).
"""
import json, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

W = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from search import no_contacts  # noqa: E402
TOOLS = "Read,Write,WebSearch,WebFetch"
BLOCKED = "Your IT Admin has blocked this request"


def out_of(prompt, ext="csv"):
    """work/prompt_r1_b03.md -> rater_1/batch_03.csv"""
    r, b = prompt.stem.split("_")[1:]
    return prompt.parent.parent / f"rater_{r[1:]}" / f"batch_{b[1:]}.{ext}"


def flags(tools, out):
    """The permission flags of one run. No tools named: the web run used so far."""
    if not tools:
        return ["--allowedTools", TOOLS, "--disallowedTools", "Bash"]
    return ["--tools", tools, "--allowedTools", f"Read(/{W}/**),Edit(/{out.parent}/**)", "--setting-sources", "",
            "--strict-mcp-config", "--output-format", "json"]


assert out_of(Path("x/work/prompt_r2_b07.md")) == Path("x/rater_2/batch_07.csv")


def run(prompt, model, tools=None, ext="csv"):
    out = out_of(prompt, ext)
    if out.exists():
        return f"skip {out.name}"
    log = prompt.parent / f"log_{prompt.stem[7:]}.txt"
    if log.exists() and BLOCKED in log.read_text():  # an administrator's refusal is an answer: never sent again
        return f"BLOCKED by the administrator, not sent again: {prompt.stem}"
    out.parent.mkdir(parents=True, exist_ok=True)
    ask = f"Your whole task is in this file; follow it exactly: {prompt}"
    try:
        p = subprocess.run(["claude", "-p", ask, *flags(tools, out), "--model", model],
                           cwd=W, capture_output=True, text=True, timeout=3600, stdin=subprocess.DEVNULL)
        log = p.stdout + ("\n[stderr]\n" + p.stderr if p.stderr else "")
    except subprocess.TimeoutExpired:
        log = "[timed out after 60 minutes]"
    (prompt.parent / f"log_{prompt.stem[7:]}.txt").write_text(no_contacts(log))
    if out.exists():  # a quote may hold an address or a phone number, and these files are in git
        out.write_bytes(no_contacts(out.read_text(encoding="utf-8")).encode())
    return f"{'ok' if out.exists() else 'NO OUTPUT'} {prompt.stem}"


def main():
    spec = json.loads(Path(sys.argv[1]).read_text())
    par = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    model = sys.argv[3] if len(sys.argv) > 3 else "opus"
    prompts = sorted((W / spec["out"] / "work").glob("prompt_r*_b*.md"), reverse="reverse" in sys.argv[4:])  # a second runner can start from the end
    with ThreadPoolExecutor(par) as ex:
        for msg in ex.map(lambda p: run(p, model, spec.get("tools"), spec.get("ext", "csv")), prompts):
            print(msg, flush=True)


if __name__ == "__main__":
    main()
