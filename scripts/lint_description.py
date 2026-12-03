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
        issues.append(f"长度 {len(desc)} 字符，建议 80–1024")
        suggestions.append("补足“做什么 + 何时用”，或删掉空话。")

    has_what = bool(ACTION.search(desc))
    has_when = bool(WHEN.search(desc))
    if has_what and has_when:
        score += 20
    else:
        issues.append("缺少“做什么”或“何时用”")
        suggestions.append("用公式：做什么（动词+对象+产物）+ 何时用（用户原话/文件类型）+ 不用于什么。")

    if EXCLUDES.search(desc):
        score += 20
    else:
        issues.append("缺少排除边界")
        suggestions.append("补一句“不用于……”，避免和相邻技能抢触发。")

    terms = term_candidates(desc)
    if len(terms) >= 5:
        score += 20
    else:
        issues.append(f"领域关键词偏少（识别到 {len(terms)} 个）")
        suggestions.append("加入用户真实会说的 5–8 个词：场景、文件类型、动作、同义词。")

    if not FIRST_PERSON.search(desc):
        score += 10
    else:
        issues.append("出现第一人称")
        suggestions.append("改成第三人称陈述，不用“我/我可以帮你”。")

    if not any(g in desc for g in GENERIC):
        score += 10
    else:
        issues.append("含空泛词")
        suggestions.append("删掉“强大/万能/一站式/各种任务”，换成具体任务。")

    placeholders = bool(re.search(r"\bTODO\b|\{\{[^}]+\}\}", desc, re.I))
    if placeholders:
        issues.append("含待填写的描述占位符")

    return {
        "ok": score >= 80 and 1 <= len(desc) <= 1024 and has_what and has_when and not placeholders,
        "score": score,
        "length": len(desc),
        "terms": terms[:12],
        "issues": issues,
        "suggestions": suggestions,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="检查 description 的触发质量")
    parser.add_argument("skill_dir")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result = lint(args.skill_dir)
    if args.json:
        print(json.dumps(result, ensure_ascii=True, indent=2))
    else:
        print(f"描述评分：{result['score']}/100")
        print(f"长度：{result.get('length', 0)} 字符 ｜ 关键词：{', '.join(result.get('terms', [])[:8])}")
        if result["issues"]:
            print("问题：")
            for issue in result["issues"]:
                print(f"  - {issue}")
        if result["suggestions"]:
            print("建议：")
            for suggestion in result["suggestions"]:
                print(f"  - {suggestion}")
        print("结论：" + ("通过" if result["ok"] else "需修改"))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    from lib.common import configure_console
    configure_console()
    sys.exit(main())
