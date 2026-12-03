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
    add("A 结构与规范", "SKILL.md 存在", 4 if (root / "SKILL.md").is_file() else 0, 4)
    add("A 结构与规范", "frontmatter 可解析", 4 if not info["error"] else 0, 4)
    required = sum(bool(x) for x in (name, desc))
    add("A 结构与规范", "必填字段齐全", 2 * required, 4, f"{required}/2")
    add("A 结构与规范", "name 与目录一致", 3 if vmap.get("name 格式") else 0, 3)
    add("A 结构与规范", "描述长度与字符", 3 if vmap["description 长度与字符"] else 0, 3,
        f"{len(desc)} 字符")
    add("A 结构与规范", "平台显示名一致", 2 if vmap["显示名一致"] else 0, 2)

    # B. Trigger 15
    has_what = ACTION.search(desc)
    has_when = WHEN.search(desc)
    add("B 触发质量", "做什么 + 何时用", 3 if has_what and has_when else 0, 3)
    terms = term_candidates(desc)
    add("B 触发质量", "领域关键词 ≥5", 3 if len(terms) >= 5 else (1 if len(terms) >= 3 else 0), 3,
        f"{len(terms)} 个")
    add("B 触发质量", "排除边界", 3 if EXCLUDES.search(desc) else 0, 3)
    add("B 触发质量", "第三人称", 2 if not re.search(r"(?:^|[。；;])\s*我(?:可以|会|来|将|帮你)|(?:^|\s)I\s+(?:can|will|help)\b", desc, re.I) else 0, 2)
    add("B 触发质量", "长度 80–1024", 2 if 80 <= len(desc) <= 1024 else 0, 2)
    add("B 触发质量", "非空泛", 2 if not any(g in desc for g in ("各种任务", "万能", "一站式", "强大", "全能")) else 0, 2)

    # C. Disclosure 15
    lines = len(body.splitlines())
    policy = cfg["modes"].get(mode, {})
    limit = policy.get("max_skill_lines", 500)
    add("C 渐进披露", "正文行数", 4 if lines <= limit else 0, 4, f"{lines}/{limit}")
    refs = v["references"]
    min_refs = policy.get("min_references", 0)
    add("C 渐进披露", "参考文件数量", 3 if refs >= min_refs else 0, 3, f"{refs}/{min_refs}")
    add("C 渐进披露", "链接可达", 4 if vmap.get("Markdown 链接可达", True) else 0, 4)
    add("C 渐进披露", "引用一层", 2 if vmap.get("引用只深一层", True) else 0, 2)
    add("C 渐进披露", "长文有目录", 2 if vmap.get("长参考文件有目录", True) else 0, 2)

    # D. Executability 20
    steps = len(re.findall(r"^\s*\d+\.\s+", body, re.MULTILINE))
    add("D 可执行性", "编号步骤 ≥3", 4 if steps >= 3 else (2 if steps >= 1 else 0), 4, f"{steps} 步")
    has_input = "输入" in body or "input" in body.lower()
    has_output = "输出" in body or "产出" in body or "output" in body.lower()
    add("D 可执行性", "输入输出定义", 4 if has_input and has_output else 0, 4)
    add("D 可执行性", "具体示例", 4 if re.search(r"示例|例子|举例|样例|例如|examples?\b", body, re.I) else 0, 4)
    add("D 可执行性", "失败处理", 4 if any(k in body for k in ("失败处理", "失败", "错误处理", "异常", "回退")) else 0, 4)
    checklist = len(re.findall(r"^\s*-\s*\[\s*\]", body, re.MULTILINE))
    add("D 可执行性", "验证清单 ≥3", 4 if checklist >= 3 else (2 if checklist >= 1 else 0), 4, f"{checklist} 项")

    # E. Robustness 15 (from validator; full marks when no scripts)
    add("E 健壮与安全", "无密钥/凭据", 3 if vmap.get("无密钥/凭据", True) else 0, 3)
    add("E 健壮与安全", "无绝对用户路径", 3 if vmap.get("无绝对用户路径", True) else 0, 3)
    add("E 健壮与安全", "脚本参数/帮助", 3 if vmap.get("脚本有 --help", True) else 0, 3)
    add("E 健壮与安全", "脚本错误处理", 3 if vmap.get("脚本有错误处理", True) else 0, 3)
    add("E 健壮与安全", "无禁止的脚本模式", 3 if vmap["无禁止的脚本模式"] else 0, 3)

    # F. UX 10
    head = "\n".join(body.splitlines()[:60])
    add("F 使用体验", "前 60 行有快速开始", 3 if any(k in head for k in ("快速开始", "Quick start", "30 秒")) else 0, 3)
    add("F 使用体验", "白话解释/括号", 3 if body.count("（") >= 2 or "也就是" in body else 0, 3)
    add("F 使用体验", "输出契约", 2 if ("输出契约" in body or "输出格式" in body) else 0, 2)
    headings = len(re.findall(r"^##\s+", body, re.MULTILINE))
    add("F 使用体验", "章节结构 ≥3", 2 if headings >= 3 else 0, 2, f"{headings} 个二级标题")

    # G. Maintainability 5
    meta = fm.get("metadata") or {}
    has_version = (isinstance(meta, dict) and str(meta.get("version", "")).strip() != "") or (root / "VERSION").is_file()
    add("G 可维护性", "版本信息", 2 if has_version else 0, 2)
    add("G 可维护性", "模块化", 2 if refs or (root / "scripts").is_dir() or mode == "lite" else 0, 2)
    add("G 可维护性", "无占位符", 1 if vmap.get("无占位符残留", True) else 0, 1)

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
    lines = [f"# 静态质检报告：{result.get('display_name') or result['name']}", "",
             f"- 路径：`{result['path']}`",
             f"- 模式：{result.get('mode', 'standard')}",
             f"- 总分：**{result['score']} / 100**（{result['grade']}）",
             f"- 验收线：{result['threshold']} ｜ 结论：{'通过' if result['passed'] else '不通过'}", ""]
    dims = []
    for item in result["items"]:
        if item["dim"] not in dims:
            dims.append(item["dim"])
    lines.append("| 维度 | 得分 | 满分 |")
    lines.append("| --- | --- | --- |")
    for dim in dims:
        got = sum(i["got"] for i in result["items"] if i["dim"] == dim)
        maxp = sum(i["max"] for i in result["items"] if i["dim"] == dim)
        lines.append(f"| {dim} | {got:g} | {maxp:g} |")
    if result["deductions"]:
        lines += ["", "## 扣分项", "", "| 维度 | 项目 | 扣分 | 说明 |", "| --- | --- | --- | --- |"]
        for item in result["deductions"]:
            lines.append(f"| {item['dim']} | {item['item']} | -{item['max'] - item['got']:g} | {item['note']} |")
    if result.get("validation", {}).get("errors"):
        lines += ["", "## 校验错误", ""] + [f"- {e}" for e in result["validation"]["errors"]]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="技能 100 分质检")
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
