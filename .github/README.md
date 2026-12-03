# Skill Maker

![Skill Maker · 从重复流程到可复测的技能](workflow.svg)

把一句「这件事每周都要做」，变成同事也能调用、出错时能复查的 Agent Skill。

*Build, test, and review reusable agent skills from everyday workflows.*

**下载 2.1.4**　[标准版 ZIP](../releases/Skill-Maker-2.1.4-standard.zip) · [豆包版 ZIP](../releases/Skill-Maker-2.1.4-doubao.zip)

## 用一个例子开始

在启用了 Skill Maker 的会话里，试试这句话。

> 每周我都会收到一份快递登记表。帮我把筛选流程做成技能。只保留状态为“待签收”的单号，按首次出现的顺序去重，单号开头的零要保留。用下面的样例检查，并留一份下次改脚本时还能跑的测试。

| 单号 | 状态 |
| --- | --- |
| 0017 | 待签收 |
| A-03 | 已签收 |
| 0017 | 待签收 |
| B-08 | 待签收 |

预期结果只有两行，依次是 `0017` 和 `B-08`。如果脚本把第一项写成 `17`，或把重复项保留下来，测试就应该失败。带脚本的技能会用 `SKILL.md` 说明调用方式，把输入、独立预期和断言保存在 `tests/` 中。

## 安装

| 使用环境 | 操作 |
| --- | --- |
| Codex 项目 | 下载标准版，解压到项目的 `.agents/skills/`。确认最终路径为 `.agents/skills/skill-maker/SKILL.md`。在项目的新会话中输入 `$skill-maker`，接着描述需求。 |
| 豆包个人技能 | 下载豆包版，保留 ZIP 格式。在技能管理的「插件·技能·连接器」中选「添加 → 上传技能」。导入后，从个人技能里的 **Skill Maker** 选择「在对话中使用」。 |
| 只用本地工具 | 下载并解压标准版，进入其中的 `skill-maker/` 目录。也可以直接在本仓库根目录运行下文的命令。 |

豆包版带有个人技能面板使用的展示字段。同一个请求也可能匹配豆包内置的创建器，需要指定 Skill Maker 时，从个人技能条目进入最直接。

## 还可以用它做什么

| 你的请求 | 可以检查的交付结果 |
| --- | --- |
| “把这个重复流程做成技能” | 调用条件、输入输出约定、可复用的步骤，必要时附带业务脚本和样例。 |
| “给现有技能补验收” | 将原始输入与预期结果分开保存，让用例能检出业务错误，例如金额错误、漏行、把“待人工”写成“通过”。 |
| “只检查这个技能包” | 在副本中复现问题，列出文件位置、实际输出和修正建议。 |
| “批量检查并打包” | 逐包报告结构、描述、资源链接与脚本问题，按目标平台导出 ZIP。 |

## 在本地复测

命令行工具需要 **Python 3.10+**。在项目虚拟环境中安装依赖，然后从仓库根目录或解压后的 `skill-maker/` 执行。若使用 GitHub 的「Download ZIP」下载源码，先把解压出来的外层目录改名为 `skill-maker`；校验会比较目录名和技能标识。

```bash
python -m pip install -r requirements.txt
python scripts/validate_skill.py . --json
python tests/check_cli.py ../skill-maker-check-001
```

最后一条命令需要一个尚未存在的目录。它会准备临时技能，调用真实命令，并把本轮结果写入新目录。再次复测时可以把末尾改为 `002`。在 Windows、Python 3.12.8 和 PyYAML 6.0.3 下，本版实跑结果为 **7 项通过、0 项失败、0 项待人工**。其中既有正常用例，也有失效链接、Python 语法错误、拼错断言和待人工证据等反例。

评审你自己的技能时，把下面命令中的 `../my-skill` 换成实际目录。

```bash
python scripts/score_skill.py ../my-skill --format json
python scripts/run_acceptance.py ../my-skill --json
```

第一条给出静态评分。第二条核对目标技能已有的验收清单和存档结果。要验证这次修改，请先建新运行目录，用目标技能的实际入口生成输出，再用同一目录验收。[本轮验收步骤与 YAML 示例](../references/08-testing-protocol.md)

一次性筛表或普通润色可直接交给当前助手。Skill Maker 适合需要重复执行、交给同事使用，或需要持续验证的工作。宿主的自动选用、文件权限和脚本执行能力取决于实际环境。编写技能时可查阅[技能入口](../SKILL.md)、[脚本示例](../references/06-scripts-and-assets.md)和[导出说明](../references/10-evolution-and-delivery.md)。

## License

[MIT](../LICENSE)
