"""Run the required checks in order and preserve their real exit codes and output."""

from datetime import datetime, timezone
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import shlex
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "reports"
STEPS = [
    (
        "1. black",
        [
            "-m",
            "black",
            "--workers",
            "1",
            "--check",
            "--diff",
            "src",
            "tests",
            "scripts",
            "vulture_whitelist.py",
        ],
    ),
    ("2. flake8", ["-m", "flake8", "src", "--extend-ignore=CCR001"]),
    (
        "3. cognitive complexity",
        ["-m", "flake8", "src", "--select=CCR001", "--max-cognitive-complexity=7"],
    ),
    ("4. pyrefly", ["-m", "pyrefly", "check"]),
    ("5. vulture", ["-m", "vulture", "src", "vulture_whitelist.py"]),
    ("6. bandit", ["-m", "bandit", "-r", "src"]),
    ("7. pytest (unit, integration and Java system tests)", ["-m", "pytest", "-q"]),
    (
        "8. vulture tests with production uses and reviewed whitelist",
        ["-m", "vulture", "src", "tests", "vulture_whitelist.py"],
    ),
    (
        "9. bandit tests with explicit finding review",
        ["scripts/review_bandit_tests.py"],
    ),
]


def main():
    OUTPUT.mkdir(exist_ok=True)
    # Pyrefly discovers dependencies through the same virtual environment.
    os.environ["PATH"] = (
        str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"]
    )
    versions = {
        name: importlib.metadata.version(name)
        for name in (
            "black",
            "flake8",
            "flake8-cognitive-complexity",
            "pyrefly",
            "vulture",
            "bandit",
            "pytest",
        )
    }
    report = [
        "# Фактический отчёт: статический анализ и CI\n",
        f"UTC: {datetime.now(timezone.utc).isoformat()}\n",
        f"Commit: `{os.getenv('GITHUB_SHA', 'local workspace')}`\n",
        f"Python: {platform.python_version()}; platform: {platform.platform()}\n",
        "## Версии\n\n```json\n" + json.dumps(versions, indent=2) + "\n```\n",
        "Проверки 1–7 блокируют цепочку при любом ненулевом коде. "
        "Дополнительный Bandit tests сохраняет исходный вывод и допускает только "
        "точно сопоставленные замечания из config/bandit-tests-reviewed.json.\n",
    ]
    results = []
    exit_code = 0
    for index, (title, args) in enumerate(STEPS, start=1):
        command = [sys.executable, *args]
        print(f"\n=== {title}: {shlex.join(command)} ===", flush=True)
        result = subprocess.run(
            command,
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            check=False,
        )
        print(result.stdout, end="", flush=True)
        print(f"Exit code: {result.returncode}", flush=True)
        (OUTPUT / f"{index:02}.log").write_text(result.stdout)
        results.append({"step": title, "command": args, "exit_code": result.returncode})
        # A long fence keeps any nested Markdown in tool output literal.
        report.append(
            f"## {title}\n\n`python {shlex.join(args)}`\n\nКод возврата: **{result.returncode}**\n\n``````text\n{result.stdout}\n``````\n"
        )
        if result.returncode:
            exit_code = result.returncode
            report.append(
                "**Цепочка остановлена; последующие проверки не запускались.**\n"
            )
            break
    status = "PASS" if exit_code == 0 else "FAIL"
    report.insert(
        1,
        f"\nРезультат: **{status}**. Выполнено {len(results)} из {len(STEPS)} шагов.\n",
    )
    (OUTPUT / "static-analysis.md").write_text("\n".join(report))
    (OUTPUT / "results.json").write_text(json.dumps(results, indent=2) + "\n")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
