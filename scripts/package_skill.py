"""Export a validated standard or Doubao ZIP. The source directory is never edited."""
import argparse
import json
from pathlib import Path
import shutil
import sys
import tempfile
import zipfile

from lib.common import distribution_files, is_link, load_skill
from validate_skill import validate
import yaml


def package(skill, output, profile):
    if is_link(skill) or not skill.is_dir():
        raise ValueError("源路径须为实际技能目录")
    skill, output = skill.resolve(), output.resolve()
    if output.is_relative_to(skill) or output.suffix.lower() != ".zip":
        raise ValueError("输出须为技能目录外的 .zip 文件")
    files, links = distribution_files(skill)
    if links:
        raise ValueError("源包包含链接")
    with tempfile.TemporaryDirectory() as temp:
        staged = Path(temp) / skill.name
        for file in files:
            relative = file.relative_to(skill)
            dest = staged / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(file, dest)
        initial = validate(staged)
        if not initial["ok"]:
            raise ValueError("源包校验失败：" + " / ".join(initial["errors"]))
        info = load_skill(staged)
        fm = info["fm"]
        native = fm.get("metadata", {}).get("format") == "doubao-native"
        if profile == "doubao" or native:
            meta = fm.setdefault("metadata", {})
            if profile == "doubao":
                display = initial["display_name"]
                if not display or not (staged / "agents/doubao.yaml").is_file():
                    raise ValueError("豆包适配需先配置展示名和 agents/doubao.yaml")
                meta.update(target="doubao", format="doubao-native", display_name=display)
                fm["display_name"] = display
            else:
                meta.pop("format", None)
                fm.pop("display_name", None)
            header = yaml.safe_dump(fm, allow_unicode=True, sort_keys=False, width=4096)
            (staged / "SKILL.md").write_text("---\n" + header + "---\n\n" + info["body"].lstrip("\n"), encoding="utf-8", newline="\n")
        report = validate(staged)
        if not report["ok"]:
            raise ValueError("导出版本校验失败：" + " / ".join(report["errors"]))
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("xb") as stream:
            try:
                with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                    for file in sorted(staged.rglob("*"), key=lambda p: p.as_posix()):
                        if file.is_file():
                            member = zipfile.ZipInfo(file.relative_to(staged.parent).as_posix())
                            member.create_system = 3
                            member.external_attr = (0o100000 | (file.stat().st_mode & 0o777)) << 16
                            member.compress_type = zipfile.ZIP_DEFLATED
                            with file.open("rb") as source, archive.open(member, "w") as target:
                                shutil.copyfileobj(source, target)
            except BaseException:
                stream.close()
                output.unlink(missing_ok=True)
                raise
    return {"ok": True, "profile": profile, "file": str(output), "name": skill.name}


def main():
    parser = argparse.ArgumentParser(description="导出标准或豆包适配技能包")
    parser.add_argument("skill", type=Path)
    parser.add_argument("new_zip", type=Path)
    parser.add_argument("--profile", choices=["standard", "doubao"], default="standard")
    args = parser.parse_args()
    try:
        result = package(args.skill, args.new_zip, args.profile)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        parser.exit(1, str(exc) + "\n")
    print(json.dumps(result, ensure_ascii=True))


if __name__ == "__main__":
    from lib.common import configure_console
    configure_console()
    main()
