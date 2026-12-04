#!/usr/bin/env python3
"""Score a skill out of 100 across seven dimensions.

Usage:
  score_skill.py <skill-dir> [--threshold 94] [--format md|json]
Exit code 0 when the package validates and its static score reaches the threshold.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from lib.common import TARGETS, WEIGHTS, grade_of, load_config, load_skill, score_threshold, term_candidates
from lint_description import ACTION, EXCLUDES, WHEN
from validate_skill import validate

BASE_WEIGHTS = dict(zip("ABCDEFG", (20, 15, 15, 20, 15, 10, 5)))


def score_skill(skill_dir: str | Path, threshold: float | None = None, *, target: str = "auto",
                legacy: bool = False, config: dict | None = None) -> dict:
    root = Path(skill_dir)
    cfg = config if config is not None else load_config()
    threshold = score_threshold(cfg["scoring"]["threshold"] if threshold is None else threshold)
    weights = dict(zip("ABCDEFG", (cfg["scoring"]["weights"][key] for key in WEIGHTS)))
    v = validate(root, target, legacy=legacy, config=cfg)
    summary = {"ok": v["ok"], "errors": v["errors"], "warnings": v["warnings"]}
    items: list[dict] = []

    def add(dim: str, name: str, got: float, maxp: float, note: str = "") -> None:
        factor = weights[dim[0]] / BASE_WEIGHTS[dim[0]]
        items.append({"dim": dim, "item": name, "got": round(got * factor, 6),
                      "max": round(maxp * factor, 6), "note": note})

    def blocked() -> dict:
        return {"path": str(root), "name": v["name"], "display_name": v["display_name"],
                "target": v["target"], "mode": v["mode"], "scope": "static", "score": 0,
                "grade": "BLOCKED", "threshold": threshold, "passed": False, "items": [],
                "deductions": [], "validation": summary, "error": "；".join(summary["errors"])}

    if not v["ok"]:
        return blocked()
    info = load_skill(root)
    if info["error"]:
        summary.update(ok=False, errors=[info["error"]])
        return blocked()

    fm = info["fm"]
    body = info["body"]
    desc = str(fm.get("description", "")).strip()
    display = v["display_name"]
    name = str(fm.get("name", "")).strip()
    mode = v["mode"]
    vmap = {c["name"]: c["ok"] for c in v["checks"]}

    # A. Structure 20
    add("A Structure", "SKILL.md present", 4 if (root / "SKILL.md").is_file() else 0, 4)
    add("A Structure", "frontmatter parses", 4 if not info["error"] else 0, 4)
    required = sum(bool(x) for x in (name, desc))
    add("A Structure", "required fields present", 2 * required, 4, f"{required}/2")
    add("A Structure", "name matches the directory", 3 if vmap.get("name format") else 0, 3)
    add("A Structure", "description length and characters", 3 if vmap["description length and characters"] else 0, 3,
        f"{len(desc)} characters")
    add("A Structure", "display name consistent", 2 if vmap["display name consistent"] else 0, 2)

    # B. Trigger 15
    has_what = ACTION.search(desc)
    has_when = WHEN.search(desc)
    add("B Triggering", "what it does + when to use it", 3 if has_what and has_when else 0, 3)
    terms = term_candidates(desc)
    add("B Triggering", "domain keywords ≥5", 3 if len(terms) >= 5 else (1 if len(terms) >= 3 else 0), 3,
        f"{len(terms)} found")
    add("B Triggering", "exclusion boundary", 3 if EXCLUDES.search(desc) else 0, 3)
    add("B Triggering", "third person", 2 if not re.search(r"(?:^|[。；;])\s*我(?:可以|会|来|将|帮你)|(?:^|\s)I\s+(?:can|will|help)\b", desc, re.I) else 0, 2)
    add("B Triggering", "length 80–1024", 2 if 80 <= len(desc) <= 1024 else 0, 2)
    add("B Triggering", "no filler", 2 if not any(g in desc for g in ("各种任务", "万能", "一站式", "强大", "全能")) else 0, 2)

    # C. Disclosure 15
    lines = len(body.splitlines())
    policy = cfg["modes"].get(mode, {})
    limit = policy.get("max_skill_lines", 500)
    add("C Progressive disclosure", "body lines", 4 if lines <= limit else 0, 4, f"{lines}/{limit}")
    refs = v["references"]
    min_refs = policy.get("min_references", 0)
    add("C Progressive disclosure", "reference count", 3 if refs >= min_refs else 0, 3, f"{refs}/{min_refs}")
    add("C Progressive disclosure", "links resolve", 4 if vmap.get("Markdown links resolve", True) else 0, 4)
    add("C Progressive disclosure", "references one level deep", 2 if vmap.get("references one level deep", True) else 0, 2)
    add("C Progressive disclosure", "long references have a contents list", 2 if vmap.get("long references have a contents list", True) else 0, 2)

    # D. Executability 20
    steps = len(re.findall(r"^\s*\d+\.\s+", body, re.MULTILINE))
    add("D Executability", "numbered steps ≥3", 4 if steps >= 3 else (2 if steps >= 1 else 0), 4, f"{steps} steps")
    has_input = "输入" in body or "input" in body.lower()
    has_output = "输出" in body or "产出" in body or "output" in body.lower()
    add("D Executability", "input and output defined", 4 if has_input and has_output else 0, 4)
    add("D Executability", "concrete example", 4 if re.search(r"示例|例子|举例|样例|例如|examples?\b", body, re.I) else 0, 4)
    add("D Executability", "failure handling", 4 if any(k in body for k in ("failure handling", "失败", "错误处理", "异常", "回退")) else 0, 4)
    checklist = len(re.findall(r"^\s*-\s*\[\s*\]", body, re.MULTILINE))
    add("D Executability", "verification checklist ≥3", 4 if checklist >= 3 else (2 if checklist >= 1 else 0), 4, f"{checklist} items")

    # E. Robustness 15 (from validator; full marks when no scripts)
    add("E Robustness and safety", "no keys or credentials", 3 if vmap.get("no keys or credentials", True) else 0, 3)
    add("E Robustness and safety", "no absolute user paths", 3 if vmap.get("no absolute user paths", True) else 0, 3)
    add("E Robustness and safety", "scripts offer help", 3 if vmap.get("scripts offer --help", True) else 0, 3)
    add("E Robustness and safety", "scripts handle errors", 3 if vmap.get("scripts handle errors", True) else 0, 3)
    add("E Robustness and safety", "no forbidden script patterns", 3 if vmap["no forbidden script patterns"] else 0, 3)

    # F. UX 10
    head = "\n".join(body.splitlines()[:60])
    add("F Usability", "quick start within 60 lines", 3 if any(k in head for k in ("快速开始", "Quick start", "30 秒")) else 0, 3)
    add("F Usability", "plain-language gloss", 3 if body.count("（") >= 2 or body.count("(") >= 2 or "也就是" in body or "that is" in body.lower() else 0, 3)
    add("F Usability", "output contract", 2 if ("output contract" in body.lower() or "输出格式" in body) else 0, 2)
    headings = len(re.findall(r"^##\s+", body, re.MULTILINE))
    add("F Usability", "section structure ≥3", 2 if headings >= 3 else 0, 2, f"{headings} level-2 headings")

    # G. Maintainability 5
    meta = fm.get("metadata") or {}
    has_version = (isinstance(meta, dict) and str(meta.get("version", "")).strip() != "") or (root / "VERSION").is_file()
    add("G Maintainability", "version information", 2 if has_version else 0, 2)
    add("G Maintainability", "modular", 2 if refs or (root / "scripts").is_dir() or mode == "lite" else 0, 2)
    add("G Maintainability", "no placeholders left", 1 if vmap.get("no placeholders left", True) else 0, 1)

    total = round(sum(i["got"] for i in items), 1)
    return {
        "path": str(root),
        "name": name or root.name,
        "display_name": display,
        "mode": mode,
        "target": v["target"],
        "scope": "static",
        "score": total,
        "grade": grade_of(total, cfg["scoring"]["bands"]),
        "threshold": threshold,
        "passed": total >= threshold,
        "items": items,
        "deductions": [i for i in items if i["got"] < i["max"]],
        "validation": summary,
    }


def to_markdown(result: dict) -> str:
    lines = [f"# Static review: {result.get('display_name') or result['name']}", "",
             f"- Path: `{result['path']}`",
             f"- Mode: {result.get('mode', 'standard')}",
             f"- Total: **{result['score']} / 100** ({result['grade']})",
             f"- Pass line: {result['threshold']} | Verdict: {'pass' if result['passed'] else 'fail'}", ""]
    dims = []
    for item in result["items"]:
        if item["dim"] not in dims:
            dims.append(item["dim"])
    lines.append("| Area | Score | Out of |")
    lines.append("| --- | --- | --- |")
    for dim in dims:
        got = sum(i["got"] for i in result["items"] if i["dim"] == dim)
        maxp = sum(i["max"] for i in result["items"] if i["dim"] == dim)
        lines.append(f"| {dim} | {got:g} | {maxp:g} |")
    if result["deductions"]:
        lines += ["", "## Deductions", "", "| Area | Item | Deduction | Note |", "| --- | --- | --- | --- |"]
        for item in result["deductions"]:
            lines.append(f"| {item['dim']} | {item['item']} | -{item['max'] - item['got']:g} | {item['note']} |")
    if result.get("validation", {}).get("errors"):
        lines += ["", "## Validation errors", ""] + [f"- {e}" for e in result["validation"]["errors"]]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Score a skill out of 100")
    parser.add_argument("skill_dir")
    parser.add_argument("--threshold", type=float)
    parser.add_argument("--target", choices=TARGETS, default="auto")
    parser.add_argument("--legacy", action="store_true")
    parser.add_argument("--config", type=Path)
    parser.add_argument("--format", choices=["md", "json"], default="md")
    args = parser.parse_args()
    try:
        result = score_skill(args.skill_dir, args.threshold, target=args.target, legacy=args.legacy,
                             config=load_config(args.config))
    except ValueError as exc:
        parser.error(str(exc))
    if args.format == "json":
        print(json.dumps(result, ensure_ascii=True, indent=2))
    else:
        print(to_markdown(result))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    from lib.common import configure_console
    configure_console()
    sys.exit(main())
