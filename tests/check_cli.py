"""Run the public CLI against disposable packages and save actual observations."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import yaml


def invoke(product, tool, *arguments):
    return subprocess.run(
        [sys.executable, "-B", str(product / "scripts" / (tool + ".py")), *map(str, arguments)],
        capture_output=True, encoding="utf-8", timeout=30,
        env=dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1"),
    )


def measure(product, sandbox):
    pkg = sandbox / "probe-task"
    pkg.mkdir()
    entry = pkg / "SKILL.md"
    template = "---\nname: probe-task\ndescription: Extract owners and actions from supplied meeting notes. Use when preparing an action list.\n---\n\n# Actions\n\nRead the notes and list each owner.\n"
    entry.write_text(template, encoding="utf-8")
    rows = ["portable valid: " + str(invoke(product, "validate_skill", pkg).returncode)]
    entry.write_text(template + "\n[Required format](missing-format.md)\n", encoding="utf-8")
    rows.append("missing link: " + str(invoke(product, "validate_skill", pkg).returncode))
    entry.write_text(template, encoding="utf-8")
    scripts = pkg / "scripts"
    scripts.mkdir()
    (scripts / "broken.py").write_text("def unfinished(\n", encoding="utf-8")
    score = invoke(product, "score_skill", pkg, "--format", "json")
    result = json.loads(score.stdout)
    blocked = score.returncode != 0 and not result["validation"]["ok"] and not result["passed"]
    rows.append("syntax error score: " + ("blocked" if blocked else "allowed"))

    tests = pkg / "tests"
    tests.mkdir()
    (tests / "result.txt").write_text("synthetic answer", encoding="utf-8")
    case = {"id": "spelling", "type": "functional", "output": "tests/result.txt",
            "checks": [{"contians": ["absent"]}]}
    plan = tests / "acceptance.yaml"
    plan.write_text(yaml.safe_dump({"cases": [case]}), encoding="utf-8")
    check = invoke(product, "run_acceptance", pkg, "--json")
    rows.append("unknown assertion: " + ("fail" if check.returncode and json.loads(check.stdout)["failed"] == 1 else "allowed"))
    case["checks"] = [{"contains": ["synthetic answer"]}]
    manual = {"id": "trigger", "type": "trigger_negative", "query": "Rewrite a letter."}
    plan.write_text(yaml.safe_dump({"cases": [case, manual]}), encoding="utf-8")
    check = invoke(product, "run_acceptance", pkg, "--json")
    status = json.loads(check.stdout)
    pending = check.returncode != 0 and status["passed"] == 1 and status["manual"] == 1
    rows.append("pending evidence: " + ("manual" if pending else "allowed"))
    duplicate = "cases:\n  - id: duplicates\n    type: functional\n    output: tests/result.txt\n    checks: [{contains: [absent]}]\n    checks: [{min_chars: 1}]\n"
    plan.write_text(duplicate, encoding="utf-8")
    check = invoke(product, "run_acceptance", pkg, "--json")
    rows.append("duplicate policy: " + ("rejected" if check.returncode and not json.loads(check.stdout)["ok"] else "allowed"))
    guide = (product / "assets" / "examples" / "example-lite-skill.md").read_text(encoding="utf-8")
    example = sandbox / "email-tone-shift"
    example.mkdir()
    entry_text = guide.split("```markdown\n", 1)[1].split("\n```", 1)[0]
    (example / "SKILL.md").write_text(entry_text + "\n", encoding="utf-8")
    rows.append("portable documentation example: " + str(invoke(product, "validate_skill", example).returncode))
    return "\n".join(rows) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Regression check that runs the public commands in a new directory")
    parser.add_argument("new_run", type=Path, help="a fresh evidence directory outside the skill directory")
    args = parser.parse_args()
    product = Path(__file__).resolve().parents[1]
    run = args.new_run.resolve()
    opened = invoke(product, "run_acceptance", product, "--start-run", run)
    if opened.returncode:
        print(opened.stdout or opened.stderr, file=sys.stderr)
        return 1
    with tempfile.TemporaryDirectory() as temp:
        observed = measure(product, Path(temp))
    output = run / "tests" / "outputs" / "cli-contract.txt"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(observed.encode("utf-8"))
    for row in observed.splitlines():
        key = row.partition(":")[0].replace(" ", "-")
        (output.parent / (key + ".txt")).write_bytes((row + "\n").encode("utf-8"))
    final = invoke(product, "run_acceptance", product, "--run-dir", run, "--require-run", "--json")
    print(final.stdout or final.stderr)
    return final.returncode


if __name__ == "__main__":
    sys.exit(main())
