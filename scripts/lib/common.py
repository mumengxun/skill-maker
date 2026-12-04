"""Shared helpers for SkillForge scripts. Standard library + PyYAML only."""
from __future__ import annotations

import os
import re
import stat
import sys
import zipfile
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError as exc:
    raise SystemExit("PyYAML is missing. Install the runtime dependencies from requirements.txt in the skill directory.") from exc

FRONTMATTER_RE = re.compile(r"\A---[ \t]*\n(.*?)^---[ \t]*(?:\n|\Z)", re.DOTALL | re.MULTILINE)
TARGETS = ("auto", "doubao", "claude", "codex", "portable")
MODES = ("lite", "standard", "deep")
CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "forge.config.yaml"
WEIGHTS = ("structure", "trigger", "disclosure", "executability", "robustness", "ux", "maintainability")


def configure_console() -> None:
    """Keep the caller's text encoding; escape only characters it cannot represent."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")


class UniqueKeysLoader(yaml.SafeLoader):
    """Reject duplicate keys instead of silently discarding an earlier setting."""

    def construct_mapping(self, node, deep=False):
        seen = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node)
            if not isinstance(key, (str, int, float, bool, type(None))):
                raise ValueError(f"YAML line {key_node.start_mark.line + 1} has an invalid key")
            if key in seen:
                raise ValueError(f"YAML line {key_node.start_mark.line + 1} has a duplicate key")
            seen.add(key)
        return super().construct_mapping(node, deep)


def yaml_mapping(text: str) -> dict:
    try:
        value = yaml.load(text, Loader=UniqueKeysLoader)
    except yaml.YAMLError as exc:
        mark = getattr(exc, "problem_mark", None)
        location = f" (line {mark.line + 1})" if mark else ""
        raise ValueError(f"Malformed YAML{location}") from exc
    if not isinstance(value, dict):
        raise ValueError("the YAML root must be a mapping")
    return value


def load_config(path: str | Path | None = None) -> dict:
    config_path = Path(path) if path is not None else CONFIG_PATH
    try:
        cfg = yaml_mapping(read_text(config_path))
        if type(cfg.get("version")) is not int or cfg["version"] not in (1, 2):
            raise ValueError("config version must be 1 or 2")
        scoring = cfg["scoring"]
        score_threshold(scoring["threshold"])
        weights = scoring["weights"]
        if set(weights) != set(WEIGHTS) or any(type(w) not in (int, float) or not 0 < w <= 100 for w in weights.values()) or abs(sum(weights.values()) - 100) > 1e-8:
            raise ValueError("scoring.weights must hold seven positive numbers summing to 100")
        bands = scoring["bands"]
        if not isinstance(bands, dict) or set(bands) != {"C", "B", "A", "S", "SS", "SSS"}:
            raise ValueError("scoring.bands is missing a grade")
        cutoffs = [score_threshold(bands[g]) for g in ("C", "B", "A", "S", "SS", "SSS")]
        if cutoffs != sorted(set(cutoffs)):
            raise ValueError("scoring.bands thresholds must increase")
        for mode in MODES:
            policy = cfg["modes"][mode]
            for key in ("max_skill_lines", "min_references", "min_scripts"):
                if type(policy[key]) is not int or policy[key] < (1 if key == "max_skill_lines" else 0):
                    raise ValueError(f"modes.{mode}.{key} is invalid")
            if type(policy["require_tests"]) is not bool:
                raise ValueError(f"modes.{mode}.require_tests must be a boolean")
        if cfg["defaults"]["mode"] not in MODES or cfg["defaults"]["target"] not in TARGETS[1:]:
            raise ValueError("defaults.mode or defaults.target is invalid")
        security = cfg["security"]
        if type(security["scan_secrets"]) is not bool:
            raise ValueError("security.scan_secrets must be a boolean")
        patterns = security["forbid_patterns"]
        if not isinstance(patterns, list) or not all(isinstance(p, str) and p for p in patterns):
            raise ValueError("security.forbid_patterns must be a list of regular expressions")
        for pattern in patterns:
            re.compile(pattern)
        return cfg
    except (OSError, KeyError, TypeError, ValueError, re.error) as exc:
        raise ValueError(f"config file {config_path.name} is invalid: {exc}") from exc


def score_threshold(value: float) -> float:
    if type(value) not in (int, float) or not 0 <= value <= 100:
        raise ValueError("the scoring threshold must lie between 0 and 100")
    return float(value)

STOPWORDS = {
    "的", "了", "和", "与", "或", "及", "在", "把", "被", "给", "对", "从", "到",
    "当", "时", "后", "前", "中", "上", "下", "等", "一个", "这个", "那个", "可以",
    "需要", "用户", "使用", "用于", "不是", "不用于", "不适用", "以及", "并且",
    "如果", "就", "都", "也", "很", "更", "最", "能", "会", "要", "请", "帮",
    "你", "我", "他", "她", "它", "我们", "你们", "他们", "这个技能", "技能",
    "输出", "输入", "生成", "整理", "提供", "支持", "完成", "进行", "通过",
}

RULE_MARKERS = ("禁止", "不要", "不得", "不应", "严禁", "避免", "反模式", "检测",
                "扫描", "示例", "例如", "如：", "不硬编码", "re.compile", "pattern",
                "forbid", "regex")


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def load_skill(skill_dir: str | Path) -> dict[str, Any]:
    """Load SKILL.md and frontmatter. Never raises for missing/broken files."""
    root = Path(skill_dir)
    info: dict[str, Any] = {
        "root": root,
        "exists": root.is_dir(),
        "md_path": root / "SKILL.md",
        "content": "",
        "fm": {},
        "body": "",
        "error": "",
    }
    if not info["exists"]:
        info["error"] = f"directory does not exist: {root}"
        return info
    if not info["md_path"].is_file():
        info["error"] = "SKILL.md is missing"
        return info
    try:
        if is_link(info["md_path"]):
            raise ValueError("SKILL.md must not be a symlink")
        info["content"] = read_text(info["md_path"])
    except (OSError, ValueError) as exc:
        info["error"] = f"cannot read SKILL.md: {exc}"
        return info
    match = FRONTMATTER_RE.match(info["content"])
    if not match:
        info["error"] = "YAML frontmatter is missing or malformed"
        return info
    try:
        fm = yaml_mapping(match.group(1))
    except ValueError as exc:
        info["error"] = f"frontmatter YAML failed to parse: {exc}"
        return info
    if not isinstance(fm, dict):
        info["error"] = "frontmatter must be a YAML mapping"
        return info
    info["fm"] = fm
    info["body"] = info["content"][match.end():]
    return info


def strip_code_fences(text: str) -> str:
    return re.sub(r"```.*?```", "", text, flags=re.DOTALL)


LINK_DEST = r"(?:<([^<>\n]+)>|((?:\\.|[^\s()<>\\]|\((?:\\.|[^\s()\\])*\))+))"
LINK_TITLE = r"""(?:[ \t\n]+(?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\((?:\\.|[^()\\])*\)))?"""
INLINE_LINK = re.compile(r"(?<!\\)\]\(\s*" + LINK_DEST + LINK_TITLE + r"\s*\)")
LINK_DEFINITION = re.compile(r"^ {0,3}\[(?:\\.|[^\]\n])+\]:[ \t]*(?:\n[ \t]*)?" + LINK_DEST, re.M)


def find_links(text: str) -> list[str]:
    """Check destinations, including Markdown reference definitions and optional titles."""
    cleaned = strip_code_fences(text)
    cleaned = re.sub(r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)", "", cleaned, flags=re.S)
    out = []
    for pattern in (INLINE_LINK, LINK_DEFINITION):
        for match in pattern.finditer(cleaned):
            link = (match[1] or match[2]).split("#", 1)[0].split("?", 1)[0]
            link = re.sub(r"\\([()<> ])", r"\1", link)
            if link and not link.lower().startswith(("http://", "https://", "mailto:")):
                out.append(link)
    return out


def term_candidates(text: str) -> list[str]:
    """Rough Chinese term extractor for keyword counting (no external deps)."""
    cleaned = re.sub(r"[\s，。；：、！？“”‘’（）()《》【】\[\]<>/\\|,.;:!?\"'`~@#$%^&*+=_-]+", "|", text)
    for word in sorted(STOPWORDS, key=len, reverse=True):
        cleaned = cleaned.replace(word, "|")
    parts = [p.strip() for p in cleaned.split("|") if p.strip()]
    terms = [p for p in parts if 2 <= len(p) <= 12 and re.search(r"[\u4e00-\u9fff]", p)]
    seen: list[str] = []
    for term in terms:
        if term not in seen:
            seen.append(term)
    if not seen:
        ignore = {"when", "user", "users", "with", "from", "using", "should", "skill", "this", "that", "into", "used"}
        seen = list(dict.fromkeys(w for w in re.findall(r"[a-z][a-z-]{3,}", text.lower()) if w not in ignore))
    return seen


def is_rule_line(line: str) -> bool:
    low = line.lower()
    return any(marker in low for marker in RULE_MARKERS)


def is_link(path: Path) -> bool:
    return path.is_symlink() or bool(getattr(path.lstat(), "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def package_files(root: Path) -> tuple[list[Path], list[Path]]:
    files, links = [], []
    def raise_error(exc: OSError) -> None:
        raise exc
    for folder, dirs, names in os.walk(root, followlinks=False, onerror=raise_error):
        directory = Path(folder)
        for name in dirs[:]:
            path = directory / name
            if is_link(path):
                dirs.remove(name)
                links.append(path)
            elif name in {".git", ".venv", "__pycache__"}:
                dirs.remove(name)
        for name in names:
            path = directory / name
            if is_link(path):
                links.append(path)
            elif path.is_file():
                files.append(path)
    return files, links


PUBLIC_ENV_TEMPLATES = {".env.example", ".env.sample", ".env.template"}
GIT_METADATA = {".git", ".github", ".gitignore", ".gitattributes", ".gitmodules"}


def private_environment(path):
    for part in path.parts:
        name = part.casefold()
        if (name == ".env" or name.startswith(".env.")) and name not in PUBLIC_ENV_TEMPLATES:
            return True
    return False


def repository_artifact(file, relative, skill_name):
    if any(part.casefold() in GIT_METADATA for part in relative.parts):
        return True
    if relative.parts[0].casefold() in {"release", "releases", "dist"}:
        return True
    if len(relative.parts) == 1 and file.suffix.lower() == ".zip":
        try:
            with zipfile.ZipFile(file) as previous:
                return f"{skill_name}/SKILL.md" in previous.NameToInfo
        except zipfile.BadZipFile:
            return False
    return False


def distribution_files(root: Path) -> tuple[list[Path], list[Path]]:
    """List the payload used by both archive export and current-run fingerprints."""
    files, links = package_files(root)
    payload = []
    for file in files:
        relative = file.relative_to(root)
        if (file.suffix in {".pyc", ".pyo"} or private_environment(relative)
                or repository_artifact(file, relative, root.name)):
            continue
        payload.append(file)
    return payload, links


def mode_of(fm: dict[str, Any]) -> str:
    meta = fm.get("metadata") or {}
    if isinstance(meta, dict):
        mode = str(meta.get("mode", "")).strip().lower()
        if mode in {"lite", "standard", "deep"}:
            return mode
    return "standard"


def grade_of(score: float, bands: dict | None = None) -> str:
    bands = load_config()["scoring"]["bands"] if bands is None else bands
    return next((g for g in ("SSS", "SS", "S", "A", "B", "C") if score >= bands[g]), "D")
