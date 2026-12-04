#!/usr/bin/env python3
"""Audit every skill under a directory: validate + score + table."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from lib.common import TARGETS, is_link, load_config, package_files, score_threshold
from score_skill import score_skill


def find_skills(root: Path) -> list[Path]:
    files, links = package_files(root)
    return sorted({p.parent for p in [*files, *links] if p.name == "SKILL.md"})


def audit(root: Path, threshold: float | None = None, *, target: str = "auto",
          legacy: bool = False, config: dict | None = None, acceptance: bool = False,
          require_run: bool = False, runs_root: Path | None = None) -> dict:
    cfg = config if config is not None else load_config()
    threshold = score_threshold(cfg["scoring"]["threshold"] if threshold is None else threshold)
    if require_run and runs_root is None:
        raise ValueError("--require-run also needs --runs-root, pointing at the parent of each skill's run directory")
    if runs_root is not None:
        runs_root = Path(runs_root).resolve()
        if not runs_root.is_dir():
            raise ValueError("the directory given to --runs-root does not exist")
    rows = []
    root_errors = []
    try:
        if not root.is_dir() or is_link(root):
            raise ValueError("the audit directory does not exist or is a link")
        files, links = package_files(root)
        root_errors.extend(f"skipped link {p.relative_to(root)}" for p in links)
        skills = sorted({p.parent for p in [*files, *links] if p.name == "SKILL.md"})
        if not skills:
            root_errors.append("no SKILL.md found")
    except (OSError, ValueError) as exc:
        root_errors.append(str(exc))
        skills = []
    for skill in skills:
        s = score_skill(skill, threshold, target=target, legacy=legacy, config=cfg)
        v = s["validation"]
        row = {
            "name": s.get("name") or skill.name,
            "display_name": s.get("display_name", ""),
            "path": str(skill),
            "mode": s.get("mode", "standard"),
            "score": s["score"],
            "grade": s["grade"],
            "passed": s["passed"],
            "errors": v["errors"],
            "warnings": v["warnings"],
        }
        if acceptance or require_run or runs_root is not None:
            if v["ok"]:
                from run_acceptance import run
                run_dir = runs_root / skill.name if runs_root is not None else None
                proof = run(skill, run_dir=run_dir, require_run=require_run)
                row["acceptance"] = proof
                if not proof["ok"]:
                    row["passed"] = False
                    row["errors"] = [*row["errors"], proof.get("error") or "task acceptance did not pass"]
            else:
                row["acceptance"] = {"ok": False, "error": "structural validation failed; task acceptance skipped"}
        rows.append(row)
    ok = not root_errors and bool(rows) and all(r["passed"] for r in rows)
    return {"root": str(root), "threshold": threshold, "ok": ok, "count": len(rows), "rows": rows,
            "errors": root_errors, "scope": "static+acceptance" if acceptance or require_run or runs_root else "static"}


def to_markdown(result: dict) -> str:
    lines = [f"# Bulk audit: {result['root']}", "",
             f"- Skills: {result['count']}",
             f"- Pass line: {result['threshold']}",
             f"- Verdict: {'all passed' if result['ok'] else 'failures present'}", "",
             "| Skill | Display name | Mode | Score | Grade | Errors | Warnings | Status |",
             "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for row in result["rows"]:
        status = "pass" if row["passed"] and not row["errors"] else "fail"
        lines.append(
            f"| {row['name']} | {row['display_name']} | {row['mode']} | {row['score']} | "
            f"{row['grade']} | {len(row['errors'])} | {len(row['warnings'])} | {status} |"
        )
    problems = [r for r in result["rows"] if r["errors"]]
    lines.extend(f"- {error}" for error in result["errors"])
    if problems:
        lines += ["", "## Error detail", ""]
        for row in problems:
            lines.append(f"### {row['name']}")
            for err in row["errors"]:
                lines.append(f"- {err}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit a directory of skills")
    parser.add_argument("root")
    parser.add_argument("--threshold", type=float)
    parser.add_argument("--target", choices=TARGETS, default="auto")
    parser.add_argument("--legacy", action="store_true")
    parser.add_argument("--config", type=Path)
    parser.add_argument("--acceptance", action="store_true", help="also verify each skill's test plan and output")
    parser.add_argument("--require-run", action="store_true", help="require traceable evidence from a new run")
    parser.add_argument("--runs-root", type=Path, help="parent directory holding each skill's run directory")
    parser.add_argument("--format", choices=["md", "json"], default="md")
    args = parser.parse_args()
    try:
        result = audit(Path(args.root), args.threshold, config=load_config(args.config),
                       legacy=args.legacy, target=args.target,
                       acceptance=args.acceptance, require_run=args.require_run, runs_root=args.runs_root)
    except ValueError as exc:
        parser.error(str(exc))
    if args.format == "json":
        print(json.dumps(result, ensure_ascii=True, indent=2))
    else:
        print(to_markdown(result))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    from lib.common import configure_console
    configure_console()
    sys.exit(main())
