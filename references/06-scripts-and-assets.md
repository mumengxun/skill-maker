# 脚本与配套材料

需要反复执行相同的提取、计算、校验或格式转换时，把计算规则写进脚本。纯文本改写可以用一组约束和示例直接完成。

## 编写命令行工具

列明输入、输出、编码、调用方式和退出码。路径由调用方提供。推荐使用标准库；需要额外依赖时在 `requirements.txt` 锁定版本，在 `metadata.runtime` 或宿主支持的 `compatibility` 写明环境。提供 `--help`，让参数错误、业务失败和成功具有可区分的退出状态。本工坊通常使用 0 表示成功、1 表示处理失败、2 表示参数错误。按用户授权范围读写；大文件按需分块，可能覆盖已有文件时提供清楚的预览或恢复途径。

## 可运行示例

将下面代码存成 `unique_lines.py`。运行 `python unique_lines.py input.txt new.txt` 会把非空行去掉首尾空白，保留每行首次出现的顺序。空输入生成空输出。输出必须是新文件。

```python
import argparse
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(description="提取不重复的非空文本行")
    parser.add_argument("input", type=Path, help="UTF-8 输入文本，支持 BOM")
    parser.add_argument("output", type=Path, help="新建的 UTF-8 输出文件")
    args = parser.parse_args()
    try:
        lines = args.input.read_text(encoding="utf-8-sig").splitlines()
        unique = dict.fromkeys(line.strip() for line in lines if line.strip())
        payload = "".join(line + "\n" for line in unique)
        with args.output.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(payload)
    except (OSError, UnicodeError) as error:
        print(f"处理失败：{error}", file=sys.stderr)
        return 1
    print(f"已写入 {len(unique)} 行")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

用四行文本 `北区、南区、北区、空行` 试跑，预期结果为「北区」和「南区」两行。用同一个输出路径再运行一次，应返回 1，原输出字节保持不变。输入与输出指向同一文件、输入缺失或编码无法解读时，也须明确报告失败。业务规则变化后，重新运行正例和能检出错误的反例。

## 目录与证据

- `scripts/` 存放业务命令；只在确实有重复逻辑时建立 `scripts/lib/`。
- `assets/templates/` 存放实际使用的模板，并说明待填项。用虚构或已获授权的脱敏数据制作示例。
- `tests/fixtures/` 独立保存输入和预期结果；`tests/acceptance.yaml` 写明实际断言。
- 本轮输出写到技能外的新运行目录。随包提供既有输出时，将其标注为存档，说明如何重新生成。参见[验收协议](08-testing-protocol.md)。
- 交付前检查包内成员。私有环境配置、缓存和临时文件留在开发环境；公开配置示例可用 `.env.example`，只填测试值。执行第三方脚本前先核对其读写路径、依赖和网络行为。
