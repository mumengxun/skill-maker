#!/usr/bin/env python3
"""Read-only validation of Agent Skills packages and declared platform conventions."""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
import unicodedata
from pathlib import Path
from urllib.parse import unquote

from lib.common import (MODES, TARGETS, find_links, is_link, load_config, load_skill,
                        package_files, read_text, yaml_mapping)

ALLOWED_KEYS = {"name", "description", "license", "allowed-tools", "metadata", "compatibility"}
CREDENTIAL = re.compile(r"sk-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----")
PASSWORD = re.compile(r"""\bpassword\s*=\s*["'][^"'\n]{6,}["']""", re.I)
USER_PATH = re.compile(r"(?:[A-Za-z]:[\\/]Users[\\/]|/(?:Users|home)/)(?!<|\$|~)[\w.-]+[\\/]", re.I)
PLACEHOLDER = re.compile(r"\{\{[^}\n]+\}\}|\bTODO\b", re.I)
TEXT_EXTENSIONS = {".md", ".yaml", ".yml", ".json", ".txt", ".py", ".sh", ".bat", ".ps1", ".js", ".toml", ".env"}
RUNNABLE = {".py", ".sh", ".ps1", ".bat", ".js"}


def validate(skill_dir: str | Path, target: str = "auto", *, legacy: bool = False,
             config: dict | None = None) -> dict:
    root = Path(skill_dir).absolute()
    result = {"path": str(root), "name": root.name, "display_name": "", "target": target,
              "mode": "portable", "ok": False, "errors": [], "warnings": [], "checks": []}

    def add(name: str, ok: bool, detail: str = "", level: str = "error") -> None:
        result["checks"].append({"name": name, "ok": bool(ok), "detail": detail if not ok else "", "level": level})
        if not ok:
            result["errors" if level == "error" else "warnings"].append(f"{name}: {detail}")

    try:
        cfg = config if config is not None else load_config()
        if not root.is_dir() or is_link(root):
            add("Directory", False, "the directory does not exist or is a link")
            return result
        files, links = package_files(root)
        add("File boundary", not links, ", ".join(str(p.relative_to(root)) for p in links[:4]))
        if links:
            return result
        info = load_skill(root)
        add("SKILL.md present", info["md_path"].is_file(), "SKILL.md is missing")
        add("frontmatter parses", not info["error"], info["error"])
        if info["error"]:
            return result
        fm, body = info["fm"], info["body"]
        meta = fm.get("metadata", {})
        meta_ok = isinstance(meta, dict) and all(isinstance(k, str) and isinstance(v, str) for k, v in meta.items())
        add("metadata type", meta_ok, "metadata must map strings to strings")
        if not meta_ok:
            return result
        name, desc = fm.get("name"), fm.get("description")
        name_ok = isinstance(name, str) and bool(name.strip())
        add("name present", name_ok, "name must be a non-empty string")
        name_ok = name_ok and len(name) <= 64 and name == name.lower() and all(
            chunk and chunk.isalnum() for chunk in name.split("-"))
        name_ok = name_ok and unicodedata.normalize("NFKC", name) == unicodedata.normalize("NFKC", root.name)
        add("name format", name_ok, "name must be lower-case letters or digits joined by hyphens, at most 64 characters, and must match the directory")
        add("description length and characters", isinstance(desc, str) and bool(desc.strip()) and len(desc) <= 1024,
            "description must be non-empty text of 1–1024 characters")
        if "compatibility" in fm:
            val = fm["compatibility"]
            add("compatibility", isinstance(val, str) and 1 <= len(val.strip()) <= 500,
                "compatibility must be text of 1–500 characters")
        for field in ("license", "allowed-tools"):
            if field in fm:
                val = fm[field]
                add(field, isinstance(val, str) and bool(val.strip()), f"{field} must be non-empty text")
        if isinstance(fm.get("allowed-tools"), str) and "," in fm["allowed-tools"]:
            add("Tool list separator", False, "allowed-tools separates tool names with spaces",
                "warning" if legacy else "error")
        declared = meta.get("target", "")
        add("Declared target", not declared or declared in TARGETS[1:], "metadata.target is invalid")
        panels = {}
        for slug in ("doubao", "openai"):
            path = root / "agents" / f"{slug}.yaml"
            if path.is_file():
                panel = yaml_mapping(read_text(path))
                iface = panel.get("interface", panel)
                value = iface.get("display_name") if isinstance(iface, dict) else None
                if value is not None or slug == "doubao":
                    add(f"agents/{slug}.yaml display name", isinstance(value, str) and bool(value.strip()),
                        "interface.display_name must be a non-empty string")
                if isinstance(value, str) and value.strip():
                    panels[slug] = value.strip()
        if target == "auto":
            target = declared or ("doubao" if (root / "agents/doubao.yaml").is_file() else "portable")
        add("Target", target in TARGETS[1:], "choose a valid target")
        extra = set(fm) - ALLOWED_KEYS
        native = meta.get("format") == "doubao-native"
        if native:
            title = fm.get("display_name")
            native_ok = (target == declared == "doubao" and isinstance(title, str) and bool(title)
                         and title == meta.get("display_name") == panels.get("doubao"))
            add("Doubao profile format", native_ok, "a Doubao package must declare the doubao target, with the same display name at the top level, in metadata and in the Doubao panel")
            if native_ok:
                extra.discard("display_name")
        elif legacy and "display_name" in extra:
            extra.remove("display_name")
            add("Legacy display name", False, "move display_name into metadata", "warning")
        add("frontmatter fields valid", not extra, f"unknown fields: {', '.join(sorted(map(str, extra)))}")
        display = meta.get("display_name", fm.get("display_name") if legacy else None)
        if display is not None:
            add("display_name format", isinstance(display, str) and bool(display.strip()), "the display name must be a non-empty string")
        if not isinstance(display, str) or not display:
            display = panels.get("doubao", panels.get("openai", ""))
        if target == "doubao":
            add("Doubao panel", "doubao" in panels, "agents/doubao.yaml is missing its display name")
            add("display_name printable", display.isprintable() and any(ch.isalnum() for ch in display) and len(display) <= 16,
                "a Doubao display name needs letters or digits, at most 16 printable characters")
        h1 = re.search(r"^#\s+(.+)$", body, re.M)
        add("display name consistent", all(v == display for v in panels.values()) and (
            not display or (h1 is not None and h1.group(1).strip() == display)),
            "the panel, metadata and body heading must agree on the display name")
        add("Body present", bool(body.strip()), "SKILL.md has no working instructions")
        mode = meta.get("mode")
        add("Mode valid", mode is None or mode in MODES, "illegal metadata.mode")
        refs = [p for p in files if p.is_relative_to(root / "references") and p.suffix.lower() == ".md"]
        scripts = [p for p in files if p.is_relative_to(root / "scripts") and p.suffix.lower() in RUNNABLE]
        policy = cfg["modes"][mode] if mode in MODES else None
        lines = len(body.strip().splitlines())
        add("body lines", lines <= (policy["max_skill_lines"] if policy else 500), f"{lines} lines",
            "error" if policy else "warning")
        add("reference count", not policy or len(refs) >= policy["min_references"], f"{len(refs)}")
        add("Script count", not policy or len(scripts) >= policy["min_scripts"], f"{len(scripts)}")
        if policy and policy["require_tests"]:
            plans = (root / "tests/acceptance.yaml", root / "evals/evals.json")
            has_cases = False
            for path in plans:
                if path.is_file():
                    if path.suffix == ".yaml":
                        entries = yaml_mapping(read_text(path)).get("cases")
                    else:
                        data = json.loads(read_text(path))
                        entries = data.get("evals") if isinstance(data, dict) else None
                    add(f"Case list {path.name}", isinstance(entries, list) and bool(entries),
                        "cases must be a non-empty list")
                    has_cases = has_cases or bool(entries)
            add("Test plan", has_cases, "tests/acceptance.yaml or evals/evals.json with real cases is missing")
        dead, nested, missing_toc = [], [], []
        direct_references = set()
        for md in [info["md_path"], *refs]:
            text = read_text(md)
            for link in find_links(text):
                loc = (md.parent / unquote(link.strip("<>"))).resolve()
                if not loc.is_relative_to(root.resolve()) or not loc.exists():
                    dead.append(f"{md.name} → {link}")
                elif loc in refs:
                    if md == info["md_path"]:
                        direct_references.add(loc)
                    elif loc not in direct_references:
                        nested.append(f"{md.name} → {loc.name}")
            if md in refs and len(text.splitlines()) > 100 and not re.search(
                    r"目录|Contents|\]\(#", "\n".join(text.splitlines()[:30]), re.I):
                missing_toc.append(md.name)
        add("Markdown links resolve", not dead, ", ".join(dead[:5]))
        add("references one level deep", not nested, ", ".join(nested[:4]), "warning")
        add("long references have a contents list", not missing_toc, ", ".join(missing_toc[:4]), "warning")
        leftovers = [str(n) for n, line in enumerate(body.splitlines(), 1)
                     if PLACEHOLDER.search(line) and not re.search(r"禁止|不要|删除占位|不要留|不得|清理占位|示例占位", line)]
        if isinstance(desc, str) and PLACEHOLDER.search(desc):
            leftovers.append("description")
        add("no placeholders left", not leftovers, ", ".join(leftovers[:5]))
        syntax, no_help, no_handling, secrets, absolute, forbidden = [], [], [], [], [], []
        patterns = [re.compile(s) for s in cfg["security"].get("forbid_patterns", [])]
        for path in files:
            ext = path.suffix.lower()
            dotenv = path.name.casefold() == ".env" or path.name.casefold().startswith(".env.")
            if ext not in TEXT_EXTENSIONS and not dotenv:
                continue
            text = read_text(path)
            relative = path.relative_to(root)
            if ext == ".py":
                try:
                    ast.parse(text, filename=str(relative))
                except SyntaxError as exc:
                    syntax.append(f"{relative}:{exc.lineno} {exc.msg}")
                if path in scripts and path.parent == root / "scripts" and "__main__" in text:
                    if not any(k in text for k in ("argparse", "--help", "click.", "typer.")):
                        no_help.append(str(relative))
                    if not any(k in text for k in ("try:", "except ", "sys.exit", "SystemExit")):
                        no_handling.append(str(relative))
            for lineno, line in enumerate(text.splitlines(), 1):
                location = f"{relative}:{lineno}"
                if cfg["security"]["scan_secrets"] and (CREDENTIAL.search(line) or PASSWORD.search(line)):
                    secrets.append(location)
                if USER_PATH.search(line):
                    absolute.append(location)
                if ext in RUNNABLE and not line.lstrip().startswith("#") and any(p.search(line) for p in patterns):
                    forbidden.append(location)
        add("Script syntax", not syntax, ", ".join(syntax[:4]))
        add("scripts offer --help", not no_help, ", ".join(no_help[:4]), "warning")
        add("scripts handle errors", not no_handling, ", ".join(no_handling[:4]), "warning")
        add("no keys or credentials", not secrets, ", ".join(secrets[:4]))
        add("no absolute user paths", not absolute, ", ".join(absolute[:4]))
        add("no forbidden script patterns", not forbidden, ", ".join(forbidden[:4]))
        result.update(name=name, display_name=display, target=target, mode=mode or "portable",
                      references=len(refs), scripts=len(scripts), lines=lines)
    except (OSError, ValueError, re.error, RuntimeError) as exc:
        add("Read and check", False, str(exc))
    result["ok"] = not result["errors"]
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a skill against the open format and a target platform")
    parser.add_argument("skill_dir")
    parser.add_argument("--target", choices=TARGETS, default="auto")
    parser.add_argument("--legacy", action="store_true", help="read a legacy top-level display_name and suggest migrating it")
    parser.add_argument("--config", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        cfg = load_config(args.config)
    except ValueError as exc:
        parser.error(str(exc))
    result = validate(args.skill_dir, args.target, legacy=args.legacy, config=cfg)
    if args.json:
        print(json.dumps(result, ensure_ascii=True, indent=2))
    else:
        print(f"Validating {result['path']}")
        for check in result["checks"]:
            mark = "[OK]" if check["ok"] else ("[ERROR]" if check["level"] == "error" else "[WARN]")
            print(f"  {mark} {check['name']}" + (f" — {check['detail']}" if not check["ok"] else ""))
        print(f"Errors {len(result['errors'])}, warnings {len(result['warnings'])}")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    from lib.common import configure_console
    configure_console()
    sys.exit(main())
