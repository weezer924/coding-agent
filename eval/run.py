import os
import shutil
import subprocess
import sys
import tempfile
import time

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
        "workdir": workdir,
    }


if __name__ == "__main__":
    print(run_task("eval/tasks/01_fix_bug", "claude"))
