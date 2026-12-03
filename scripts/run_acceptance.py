#!/usr/bin/env python3
"""Verify declared artifacts or check outputs from a new, fingerprinted run directory."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path, PureWindowsPath

from lib.common import distribution_files, yaml_mapping

import yaml


MANIFEST = "run-manifest.json"
MANUAL_TYPES = {"trigger_positive", "trigger_negative", "adversarial", "boundary", "regression"}
CASE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,95}")
PLAN_FIELDS = {"skill", "version", "cases", "scope", "required_case_types"}
CASE_FIELDS = {"id", "type", "input"}
EXTENSION_NAME = re.compile(r"x-[a-zA-Z0-9][a-zA-Z0-9_.-]*")
ERRORS = (ValueError, OSError, RuntimeError, yaml.YAMLError)
EXCLUDED = {("tests", "outputs"), ("tests", "evidence")}


def required_text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} 须为非空字符串")
    return value


def inside(root: Path, value) -> Path:
    raw = required_text(value, "路径")
    win = PureWindowsPath(raw)
    if win.drive or win.root or ":" in raw or "\\" in raw or ".." in win.parts or "\x00" in raw:
        raise ValueError(f"路径须为目录内的相对路径：{raw!r}")
    root = root.resolve()
    target = (root / raw).resolve()
    if not target.is_relative_to(root) or target == root:
        raise ValueError(f"路径超出目录：{raw!r}")
    return target


def source_file(root, value):
    path = inside(root, value)
    if path.relative_to(root).parts[:2] in EXCLUDED or not path.is_file():
        raise ValueError(f"输入或预期文件缺失，或位于产出目录：{value}")
    return path


def file_hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def skill_fingerprint(root):
    digest = hashlib.sha256()
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if (relative.parts[:2] in EXCLUDED or "__pycache__" in relative.parts
                or ".git" in relative.parts or path.suffix in {".pyc", ".pyo"}):
            continue
        if not path.resolve().is_relative_to(root):
            raise ValueError(f"技能资源链接越界：{relative}")
        if path.is_file():
            digest.update(relative.as_posix().encode() + b"\x00" + bytes.fromhex(file_hash(path)))
    return digest.hexdigest()


def distribution_fingerprint(root, plan):
    files, links = distribution_files(root)
    if links:
        raise ValueError("源包包含链接，无法生成可发布技能的指纹")
    payload = {path for path in files if path.relative_to(root).parts[:2] not in EXCLUDED}
    for case in plan["cases"]:
        if not isinstance(case, dict):
            continue
        sources = [case["input"]] if "input" in case else []
        checks = case.get("checks")
        if isinstance(checks, list):
            sources.extend(check["equals_fixture"] for check in checks
                           if isinstance(check, dict) and "equals_fixture" in check)
        for value in sources:
            if source_file(root, value) not in payload:
                raise ValueError(f"验收输入或预期未随技能发布：{value}")
    digest = hashlib.sha256(b"skill-maker-run-v2\x00")
    for path in sorted(payload, key=lambda p: p.relative_to(root).as_posix()):
        digest.update(path.relative_to(root).as_posix().encode() + b"\x00" + bytes.fromhex(file_hash(path)))
    return digest.hexdigest()


def extension_names(mapping, allowed, location):
    names = []
    for key in mapping:
        if key in allowed:
            continue
        if not isinstance(key, str) or not EXTENSION_NAME.fullmatch(key):
            raise ValueError(f"{location} 含未知字段 {key!r}，可用字段为 {', '.join(sorted(allowed))}")
        names.append(key)
    return sorted(names)


def load_plan(skill):
    spec = yaml_mapping(inside(skill, "tests/acceptance.yaml").read_text(encoding="utf-8-sig"))
    extensions = {}
    names = extension_names(spec, PLAN_FIELDS, "验收计划顶层")
    if names:
        extensions["plan"] = names
    if not isinstance(spec.get("cases"), list) or not spec["cases"]:
        raise ValueError("验收文件需要非空 cases 列表")
    for index, case in enumerate(spec["cases"]):
        if not isinstance(case, dict):
            continue  # The execution report identifies malformed cases individually.
        kind = case.get("type", "functional")
        if kind == "functional":
            allowed = CASE_FIELDS | {"output", "checks"}
        elif kind in ("trigger_positive", "trigger_negative"):
            allowed = CASE_FIELDS | {"query", "should_trigger"}
        else:
            allowed = CASE_FIELDS | {"query", "expect"}
        location = f"cases[{index}]"
        names = extension_names(case, allowed, location)
        if names:
            extensions[location] = names
    return spec, extensions


def start_run(root, directory):
    root, directory = Path(root).resolve(), Path(directory).resolve()
    if directory.is_relative_to(root):
        raise ValueError("请在技能目录外创建独立的运行目录")
    if not inside(root, "tests/acceptance.yaml").is_file() or not inside(root, "SKILL.md").is_file():
        raise ValueError("技能入口或验收用例缺失")
    spec, extensions = load_plan(root)
    manifest = {"schema": 2, "id": uuid.uuid4().hex, "skill": root.name,
                "fingerprint": distribution_fingerprint(root, spec),
                "started_at": datetime.now(timezone.utc).isoformat()}
    if extensions:
        manifest["extension_fields"] = extensions
    directory.mkdir(parents=True, exist_ok=False)
    try:
        (directory / MANIFEST).write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        for folder in ("tests/outputs", "tests/evidence"):
            (directory / folder).mkdir(parents=True)
    except OSError:
        # Only remove the newly created directory if it is still empty.
        if not any(directory.iterdir()):
            directory.rmdir()
        raise
    return {"ok": True, "run_dir": str(directory), **manifest}


def check_file(path: Path, checks, root=None, *, source_root=None, input_path=None):
    """Check a single artifact. Relative output paths use root, contract fixtures use source_root."""
    root = Path(root or path.parent).resolve()
    sources = Path(source_root or root).resolve()
    path = path.resolve()
    problems = []
    try:
        if not path.is_relative_to(root) or not path.is_file():
            raise ValueError(f"产出文件缺失或越界：{path.name}")
        if not isinstance(checks, list) or not checks:
            raise ValueError("checks 须包含至少一条断言")
        text = None
        for entry in checks:
            if not isinstance(entry, dict) or len(entry) != 1:
                raise ValueError("每条检查须为单键对象")
            key, value = next(iter(entry.items()))
            if key == "file_exists":
                if not inside(root, value).is_file():
                    problems.append(f"缺少文件：{value}")
                continue
            if key in {"equals_fixture", "sha256"}:
                if key == "equals_fixture":
                    fixture = source_file(sources, value)
                    if fixture == path:
                        raise ValueError("预期文件与输出必须独立")
                    expected = file_hash(fixture)
                else:
                    expected = required_text(value, key).lower()
                    if not re.fullmatch(r"[a-f0-9]{64}", expected):
                        raise ValueError("sha256 须为 64 位十六进制摘要")
                if file_hash(path) != expected:
                    problems.append(f"{key} 与产物内容不符")
                continue
            if key not in {"contains", "forbidden", "min_chars", "regex", "source_facts"}:
                raise ValueError(f"不支持的断言：{key}")
            if text is None:
                text = path.read_text(encoding="utf-8-sig")
            if key == "min_chars":
                if type(value) is not int or value <= 0:
                    raise ValueError("min_chars 须为正整数")
                if len(text) < value:
                    problems.append(f"字符数 {len(text)} < {value}")
            elif key == "regex":
                try:
                    matched = re.search(required_text(value, key), text)
                except re.error as exc:
                    raise ValueError(f"无效的正则表达式：{exc}") from exc
                if not matched:
                    problems.append(f"未匹配：{value}")
            else:
                if not isinstance(value, list) or not value:
                    raise ValueError(f"{key} 须为非空字符串列表")
                source = None
                if key == "source_facts":
                    if not input_path:
                        raise ValueError("source_facts 需要声明 input")
                    source = input_path.read_text(encoding="utf-8-sig")
                for token in value:
                    required_text(token, key)
                    if source is not None and token not in source:
                        problems.append(f"输入缺少声明的事实：{token}")
                    if (token in text) == (key == "forbidden"):
                        problems.append(f"{key} 未满足：{token}")
    except ERRORS as exc:
        problems.append(str(exc))
    return not problems, problems


def check_case(case, skill, artifacts, run_id):
    cid, kind = case["id"], case.get("type", "functional")
    item = {"id": cid, "type": kind, "status": "fail", "verification": "artifact", "notes": []}
    kind = required_text(kind, "type")
    input_path = source_file(skill, case["input"]) if "input" in case else None
    if kind == "functional":
        relative = required_text(case.get("output"), "output")
        output = inside(artifacts, relative)
        if output == input_path or (run_id and output == artifacts / MANIFEST):
            raise ValueError("产物须与输入、运行清单分开")
        ok, notes = check_file(output, case.get("checks"), artifacts,
                               source_root=skill, input_path=input_path)
        item.update(status="pass" if ok else "fail", notes=notes, output=relative)
        if input_path:
            item["input_sha256"] = file_hash(input_path)
        if output.is_file():
            item["output_sha256"] = file_hash(output)
        return item
    if kind not in MANUAL_TYPES:
        raise ValueError(f"不支持的用例类型：{kind}")
    if kind in {"trigger_positive", "trigger_negative"}:
        required_text(case.get("query"), "query")
        expected = kind == "trigger_positive"
        if case.get("should_trigger", expected) is not expected:
            raise ValueError("should_trigger 与用例类型不一致")
    else:
        expected = required_text(case.get("expect"), "expect")
        if input_path is None:
            required_text(case.get("query"), "query")
    evidence = inside(artifacts, f"tests/evidence/{cid}.json")
    item["verification"] = "recorded_observation"
    if not evidence.is_file():
        item.update(status="manual", notes=[f"等待实际观测与记录：tests/evidence/{cid}.json"])
        return item
    observed = json.loads(evidence.read_text(encoding="utf-8-sig"))
    if not isinstance(observed, dict) or observed.get("case") != cid:
        raise ValueError("观测记录的 case 与当前用例不符")
    if run_id and observed.get("run_id") != run_id:
        raise ValueError("观测记录属于其他轮次")
    observer = required_text(observed.get("observer"), "observer")
    evidence_path = inside(artifacts, observed.get("transcript"))
    if evidence_path == evidence or evidence_path == artifacts / MANIFEST or not evidence_path.is_file() or not evidence_path.stat().st_size:
        raise ValueError("缺少独立的原始观测记录")
    actual = observed.get("actual")
    if type(actual) is not type(expected) or actual != expected:
        item["notes"].append(f"观测结果 {actual!r} 与期望 {expected!r} 不符")
    else:
        item["status"] = "pass"
    item.update(observer=observer, transcript=observed["transcript"], transcript_sha256=file_hash(evidence_path))
    return item


def run(skill_dir, run_dir=None, require_run=False):
    skill = Path(skill_dir).resolve()
    mode = "current_run" if run_dir else "archived"
    result = {"path": str(skill), "evidence_mode": mode, "ok": False, "release_ready": False,
              "scope": "declared_cases_only", "declared_case_types": {}, "required_case_types": {},
              "passed": 0, "failed": 0, "manual": 0, "total": 0, "cases": [], "error": ""}
    try:
        if require_run and run_dir is None:
            raise ValueError("本轮证据缺失。先 --start-run，再 --run-dir 指定同一目录")
        spec, extensions = load_plan(skill)
        if extensions:
            result["extension_fields"] = extensions
        if "skill" in spec and spec["skill"] != skill.name:
            raise ValueError(f"验收文件 skill 与目录名不符：{spec['skill']!r}")
        result["declared_case_types"] = dict(Counter(
            case.get("type", "functional") if isinstance(case, dict) and isinstance(case.get("type", "functional"), str)
            else "invalid" for case in spec["cases"]))
        if spec.get("scope", "declared_cases_only") != "declared_cases_only":
            raise ValueError("验收范围仅支持 declared_cases_only；更广的覆盖要求请用 required_case_types 明确声明")
        coverage = spec.get("required_case_types", {})
        if not isinstance(coverage, dict):
            raise ValueError("required_case_types 须为类型和最少用例数的映射")
        for kind, count in coverage.items():
            if kind not in MANUAL_TYPES | {"functional"} or type(count) is not int or count < 1:
                raise ValueError(f"用例类型或最少用例数无效：{kind!r}")
        result["required_case_types"] = coverage
        missing = [f"{kind} 需要 {count}，实际 {result['declared_case_types'].get(kind, 0)}"
                   for kind, count in coverage.items() if result["declared_case_types"].get(kind, 0) < count]
        if missing:
            raise ValueError("计划未覆盖明确声明的用例数量：" + "；".join(missing))
        artifacts, run_id = skill, None
        if run_dir:
            artifacts = Path(run_dir).resolve()
            if artifacts.is_relative_to(skill):
                raise ValueError("运行目录须位于技能目录外")
            manifest = json.loads(inside(artifacts, MANIFEST).read_text(encoding="utf-8-sig"))
            schema = manifest.get("schema") if isinstance(manifest, dict) else None
            if type(schema) is not int or schema not in (1, 2):
                raise ValueError("运行清单版本无效，请开启新一轮")
            fingerprint = skill_fingerprint(skill) if schema == 1 else distribution_fingerprint(skill, spec)
            if manifest.get("skill") != skill.name or manifest.get("fingerprint") != fingerprint:
                raise ValueError("技能、用例或输入已变化，请开启新一轮")
            run_id = required_text(manifest.get("id"), "run_id")
            result["run_id"] = run_id
        seen = set()
        for index, case in enumerate(spec["cases"], 1):
            cid = case.get("id") if isinstance(case, dict) else None
            try:
                if not isinstance(cid, str) or not CASE_ID.fullmatch(cid) or cid in seen:
                    raise ValueError("用例 ID 缺失、重复或含非法字符")
                seen.add(cid)
                item = check_case(case, skill, artifacts, run_id)
            except ERRORS as exc:
                item = {"id": cid or f"#{index}", "type": case.get("type") if isinstance(case, dict) else None,
                        "status": "fail", "notes": [str(exc)]}
            result["cases"].append(item)
        statuses = [item["status"] for item in result["cases"]]
        result.update(total=len(statuses), passed=statuses.count("pass"),
                      failed=statuses.count("fail"), manual=statuses.count("manual"),
                      ok=all(status == "pass" for status in statuses))
        result["release_ready"] = result["ok"] and mode == "current_run"
    except ERRORS as exc:
        result["error"] = str(exc)
    return result


def main():
    parser = argparse.ArgumentParser(description="验收存档或本轮产物；命令仅检查已生成的输出")
    parser.add_argument("skill_dir")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--start-run", metavar="NEW_DIR", help="在技能目录外创建独立的新一轮目录")
    group.add_argument("--run-dir", help="检查该轮目录中的新产物和观测记录")
    parser.add_argument("--require-run", action="store_true", help="缺少本轮证据时失败")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if args.start_run:
        try:
            result = start_run(args.skill_dir, args.start_run)
        except ERRORS as exc:
            result = {"ok": False, "error": str(exc)}
    else:
        result = run(args.skill_dir, args.run_dir, args.require_run)
    if args.json or args.start_run:
        print(json.dumps(result, ensure_ascii=True, indent=2))
    else:
        print(f"本计划声明用例的证据 {result['evidence_mode']} ｜ 通过 {result['passed']} ｜ 失败 {result['failed']} ｜ 待人工 {result['manual']}")
        for case in result["cases"]:
            print(f"[{case['status']}] {case['id']}  {' / '.join(case['notes'])}")
        if result["error"]:
            print(result["error"])
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    from lib.common import configure_console
    configure_console()
    sys.exit(main())
