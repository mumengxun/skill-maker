#!/usr/bin/env python3
"""Build a platform-specific draft in a staging folder and publish it when complete."""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path, PureWindowsPath

from lib.common import load_config

NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
TARGETS = ("doubao", "claude", "codex", "portable")
MODES = ("lite", "standard", "deep")
TEMPLATE = Path(__file__).resolve().parents[1] / "assets/templates/SKILL.template.md"
DESCRIPTION_DRAFT = "{{说明用途、输入和用户调用场景}}"


def yaml_string(value):
    return json.dumps(value, ensure_ascii=False)


def one_line(value, label, limit):
    value = value.strip()
    if not value or len(value) > limit or any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise ValueError(f"{label} 需要 1–{limit} 个单行可打印字符")
    return value


def init_skill(name, path, display_name, short, mode, target, description=DESCRIPTION_DRAFT, *, json_only=False):
    try:
        if not NAME.fullmatch(name) or len(name) > 64 or PureWindowsPath(name).is_reserved():
            raise ValueError("技能标识须为可用的 kebab-case 名称，最多 64 个字符")
        if mode not in MODES or target not in TARGETS:
            raise ValueError("未知的模式或平台")
        display_name = one_line(display_name, "展示名", 64)
        if target == "doubao" and (len(display_name) > 16 or not any(ch.isalnum() for ch in display_name)):
            raise ValueError("豆包展示名应包含文字或数字，最多 16 个字符")
        description = one_line(description, "描述", 1024)
        short = one_line(short, "面板简介", 128) if short else ""
        parent = Path(path).resolve()
        root = parent / name
        if root.exists() or root.is_symlink():
            raise FileExistsError(f"目录已存在：{root}")
        tokens = {"name_yaml": yaml_string(name), "display_yaml": yaml_string(display_name),
                  "description_yaml": yaml_string(description), "mode_yaml": yaml_string(mode),
                  "target_yaml": yaml_string(target), "display_name": display_name}
        template = TEMPLATE.read_text(encoding="utf-8-sig")
        content = re.sub(r"\{\{([a-z_]+)\}\}", lambda m: tokens.get(m[1], m[0]), template)
        parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".skill-draft-", dir=parent) as staging:
            draft = Path(staging) / name
            draft.mkdir()
            (draft / "SKILL.md").write_text(content, encoding="utf-8")
            (draft / "VERSION").write_text("0.1.0\n", encoding="utf-8")
            if target in {"codex", "doubao"}:
                agents = draft / "agents"
                agents.mkdir()
                interface = "interface:\n  display_name: " + yaml_string(display_name) + "\n"
                if short:
                    interface += "  short_description: " + yaml_string(short) + "\n"
                interface += "  default_prompt: " + yaml_string("使用 $" + name + " 处理这份输入。") + "\n"
                (agents / "openai.yaml").write_text(interface, encoding="utf-8")
                if target == "doubao":
                    (agents / "doubao.yaml").write_text(
                        interface + "\npolicy:\n  allow_implicit_invocation: true\n", encoding="utf-8")
            tests = draft / "tests"
            tests.mkdir()
            (tests / "acceptance.yaml").write_text(
                f"skill: {yaml_string(name)}\n# 按真实输入、期望和判断条件补充用例后再验收。\ncases: []\n",
                encoding="utf-8")
            if root.exists() or root.is_symlink():
                raise FileExistsError(f"目录已存在：{root}")
            draft.rename(root)
        if not json_only:
            print(f"已生成草稿：{root}")
        print(json.dumps({"ok": True, "path": str(root), "mode": mode, "target": target},
                         ensure_ascii=True))
        return root
    except (OSError, ValueError) as exc:
        if json_only:
            print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=True))
        else:
            print(f"生成失败：{exc}", file=sys.stderr)
        return None


def main():
    parser = argparse.ArgumentParser(description="Skill Maker 脚手架")
    parser.add_argument("skill_name", help="也是目录名的小写标识")
    parser.add_argument("--path", required=True, help="技能存放的父目录")
    parser.add_argument("--display-name", required=True)
    parser.add_argument("--short-description", default="", help="可选面板简介")
    parser.add_argument("--description", default=DESCRIPTION_DRAFT, help="用途和触发条件")
    parser.add_argument("--mode", choices=MODES)
    parser.add_argument("--target", choices=TARGETS)
    parser.add_argument("--json", action="store_true", help="只输出机器可读结果")
    args = parser.parse_args()
    try:
        defaults = load_config()["defaults"]
    except (KeyError, OSError, ValueError) as exc:
        parser.exit(1, f"配置读取失败：{exc}\n")
    root = init_skill(args.skill_name, args.path, args.display_name, args.short_description,
                      args.mode or defaults["mode"], args.target or defaults["target"], args.description,
                      json_only=args.json)
    return 0 if root else 1


if __name__ == "__main__":
    from lib.common import configure_console
    configure_console()
    sys.exit(main())
