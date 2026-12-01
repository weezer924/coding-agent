import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent import Agent  # noqa: E402
from brain import BRAINS  # noqa: E402
from tools import tools  # noqa: E402


def run_task(task_dir, brain_name):
    task_dir = os.path.abspath(task_dir)
    hidden = os.path.join(task_dir, "hidden_tests")
    workdir = tempfile.mkdtemp(prefix="nanocode-eval-")
    original_cwd = os.getcwd()

    # 1. Copy the task without the answer key.
    shutil.copytree(
        task_dir, workdir, dirs_exist_ok=True,
        ignore=shutil.ignore_patterns("hidden_tests"),
    )

    try:
        # 2. Run the agent inside the copy.
        os.chdir(workdir)
        brain = BRAINS[brain_name](tools=tools)
        agent = Agent(brain, brain_name=brain_name, tools=tools, mode="act")
        with open("task.md") as f:
            prompt = f.read()

        started = time.time()
        agent.handle_input(prompt)
        seconds = time.time() - started

        # 3. Grade: drop the hidden tests next to the code and run pytest.
        shutil.copytree(hidden, workdir, dirs_exist_ok=True)
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "-q"],
            capture_output=True, text=True, timeout=120,
        )
        passed = result.returncode == 0
    finally:
        os.chdir(original_cwd)

    return {
        "task": os.path.basename(task_dir),
        "brain": brain_name,
        "passed": passed,
        "seconds": round(seconds, 1),
        "tool_calls": agent.tool_calls,
        "tokens": agent.total_tokens,
        "workdir": workdir,
    }


def main(brains=("claude", "sarashina")):
    here = os.path.dirname(os.path.abspath(__file__))
    tasks_dir = os.path.join(here, "tasks")
    task_dirs = sorted(
        os.path.join(tasks_dir, d) for d in os.listdir(tasks_dir)
        if os.path.isdir(os.path.join(tasks_dir, d))
    )

    rows = []
    for task_dir in task_dirs:
        for brain_name in brains:
            print(f"\n=== {os.path.basename(task_dir)} / {brain_name} ===")
            rows.append(run_task(task_dir, brain_name))

    print(f"\n{'task':<18}{'brain':<11}{'pass':<6}{'calls':<7}{'tokens':<9}{'sec':<6}")
    for r in rows:
        print(f"{r['task']:<18}{r['brain']:<11}{str(r['passed']):<6}"
              f"{r['tool_calls']:<7}{r['tokens']:<9}{r['seconds']:<6}")
    for brain_name in brains:
        mine = [r for r in rows if r["brain"] == brain_name]
        print(f"{brain_name}: {sum(r['passed'] for r in mine)}/{len(mine)} passed")

    os.makedirs(os.path.join(here, "results"), exist_ok=True)
    out = os.path.join(here, "results", datetime.now().strftime("%Y%m%d-%H%M") + ".json")
    with open(out, "w") as f:
        json.dump(rows, f, indent=2)
    print(f"saved {out}")


if __name__ == "__main__":
    main(sys.argv[1:] or ("claude", "sarashina"))
