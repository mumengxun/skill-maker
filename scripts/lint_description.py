#!/usr/bin/env python3
"""Lint a skill description: length, trigger coverage, boundary, tone."""
from __future__ import annotations

import argparse
import json
import re
import sys

from lib.common import load_skill, term_candidates

GENERIC = ("各种任务", "万能", "一站式", "强大", "全能", "任何任务", "everything")
FIRST_PERSON = re.compile(r"(?:^|[。；;])\s*我(?:可以|会|来|将|帮你)|(?:^|\s)I\s+(?:can|will|help)\b", re.I)
ACTION = re.compile(r"生成|创建|修订|改造|检查|评测|制作|维护|整理|输出|把|将|审查|转换|提取|撰写|分析|\b(?:creat|validat|triag|generat|writ|assess|summari[sz]|audit|extract|compar|analy[sz]|process|convert|transform)\w*", re.I)
WHEN = re.compile(r"用于|当用户|时使用|适用|\b(?:use\s+(?:it\s+)?(?:when|for)|when(?:ever)?\s+|for users?\b)", re.I)
EXCLUDES = re.compile(r"不用于|不适用|不要用于|不处理|不承担|不负责|不含|\b(?:not for|do not use|exclude[sd]?)\b", re.I)


def lint(skill_dir: str) -> dict:
    info = load_skill(skill_dir)
    if info["error"]:
        return {"ok": False, "score": 0, "error": info["error"], "issues": [info["error"]], "suggestions": []}
    value = info["fm"].get("description")
    desc = value.strip() if isinstance(value, str) else ""
    issues: list[str] = []
    suggestions: list[str] = []
    score = 0

    if 80 <= len(desc) <= 1024:
        score += 20
    else:
        issues.append(f"length is {len(desc)} characters; 80–1024 is recommended")
        suggestions.append("Add what it does and when to use it, or cut the filler.")

    has_what = bool(ACTION.search(desc))
    has_when = bool(WHEN.search(desc))
    if has_what and has_when:
        score += 20
    else:
        issues.append("missing either what it does or when to use it")
        suggestions.append("Use the formula: what it does (verb + object + output) + when to use it (the user's words, file types) + what it is not for.")

    if EXCLUDES.search(desc):
        score += 20
    else:
        issues.append("missing an exclusion boundary")
        suggestions.append("Add a line saying what it is not for, so it does not steal a neighbour's trigger.")

    terms = term_candidates(desc)
    if len(terms) >= 5:
        score += 20
    else:
        issues.append(f"few domain keywords (found {len(terms)})")
        suggestions.append("Add the five to eight words users really say: situations, file types, actions, synonyms.")

    if not FIRST_PERSON.search(desc):
        score += 10
    else:
        issues.append("first person detected")
        suggestions.append("Rewrite in the third person; avoid I or I can help you.")

    if not any(g in desc for g in GENERIC):
        score += 10
    else:
        issues.append("contains filler words")
        suggestions.append("Drop words such as powerful, all-in-one or any task, and name the actual task.")

    placeholders = bool(re.search(r"\bTODO\b|\{\{[^}]+\}\}", desc, re.I))
    if placeholders:
        issues.append("the description still contains a placeholder")

    return {
        "ok": score >= 80 and 1 <= len(desc) <= 1024 and has_what and has_when and not placeholders,
        "score": score,
        "length": len(desc),
        "terms": terms[:12],
        "issues": issues,
        "suggestions": suggestions,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Check the trigger quality of a description")
    parser.add_argument("skill_dir")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result = lint(args.skill_dir)
    if args.json:
        print(json.dumps(result, ensure_ascii=True, indent=2))
    else:
        print(f"Description score: {result['score']}/100")
        print(f"Length: {result.get('length', 0)} characters | Keywords: {', '.join(result.get('terms', [])[:8])}")
        if result["issues"]:
            print("Issues:")
            for issue in result["issues"]:
                print(f"  - {issue}")
        if result["suggestions"]:
            print("Suggestions:")
            for suggestion in result["suggestions"]:
                print(f"  - {suggestion}")
        print("Verdict: " + ("pass" if result["ok"] else "needs work"))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    from lib.common import configure_console
    configure_console()
    sys.exit(main())
