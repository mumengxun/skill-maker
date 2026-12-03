---
name: skill-maker
description: 创建、改造和评审可重复使用的 Agent Skill。用于“把这个流程做成技能”“给现有技能加验收”“检查这个技能包”等请求。可从口述需求起草 SKILL.md，把输入和独立预期写成测试，用正反例检查触发，或审计脚本、复算交付结果并导出豆包或通用技能包。不用于只执行一次业务任务或普通文案润色。
license: MIT
metadata:
  author: "SkillForge"
  runtime: "Python 3.10+ with PyYAML for the bundled command-line tools"
  display_name: "Skill Maker"
  version: "2.1.4"
  mode: "deep"
  target: "doubao"
---

# Skill Maker

把用户反复要做的事写成能复用、能检验的技能。先确定这次是创建、修改，还是只做评审。用户仅要求检查时，在副本中测试并返回问题及证据。

## 快速开始

1. 用一句话复述输入、产物和成功条件。用户已经给了明确样例就开工。只有会改变结果的问题才追问，优先问一个，并给出可用的默认值。
2. 从最小可用的技能开始。文本规则通常只需要一份说明。重复计算、文件转换或批量校验适合写成脚本。升级旧包时先保存可回退的副本和同一输入在旧版的实际结果。
3. 创建或升级带业务脚本的可复用技能时，把最小输入和独立推算的预期结果放进新技能的 `tests/fixtures/`，把实际断言写进 `tests/acceptance.yaml`。这样下次改脚本的人也能复测。用户明确限定交付文件时按其要求调整。
4. 在本工坊目录调用 `python scripts/run_acceptance.py 新技能目录 --start-run 新运行目录`，让业务脚本读取样例，并将结果写入新运行目录中测试清单指定的位置。再调用 `python scripts/run_acceptance.py 新技能目录 --run-dir 新运行目录 --require-run --json`。交付前打开结果核对事实，报告实测通过数、失败数和待确认项。断言格式见[含可运行示例的测试协议](references/08-testing-protocol.md)。

**示例**　用户说“每周都要把几个人的周报合起来，做成技能”。先确认重复条目如何合并（也就是同一事项出现两次时保留哪一条）。若用户只要求“把这周的周报合一下”，直接处理本周材料即可。

## 从需求到可复用的实现

| 需要做什么 | 操作和资料 |
| --- | --- |
| 听清模糊需求 | 记下使用人、触发语、输入、产物、成功标准和禁区。有多个合理方案时说明选择。见[访谈协议](references/01-intake-protocol.md)和[领域问句](assets/questionnaires/intake-question-bank.md)。 |
| 拆分复杂任务 | 按工作流、知识、工具、审核或编排选择骨架；记录会造成错误或返工的风险。见[架构模式](references/03-architecture-patterns.md)和[预演问题](assets/questionnaires/premortem-question-bank.md)。 |
| 选工具和权限 | 查询当前宿主实际提供的工具。沿用用户已授权的目的和范围；跨账号、上传资料、覆盖其他项目等新增影响先确认。见[能力选择](references/02-capability-selection.md)和[权限处理](references/09-security-and-permissions.md)。 |
| 写技能包 | 先确定公开格式和目标平台，再写脚本和简短入口。见[写作标准](references/05-authoring-standard.md)、[描述写法](references/04-description-writing.md)和[脚本与资产](references/06-scripts-and-assets.md)。 |
| 验收、评分与交付 | 使用[测试协议](references/08-testing-protocol.md)和[评分说明](references/07-quality-rubric.md)。维护已有技能时见[版本和交付](references/10-evolution-and-delivery.md)。公开规范出处见[设计依据](references/11-research-notes.md)。 |

启动时只读当前操作所需的资料。Lite 适合单一、低风险流程；Standard 用于有分支或配套资源的工作；Deep 用于多阶段、有外部依赖或后果重大的任务。输入、计算口径或脚本变化后，用同一批样例复核受影响的输出。

## 命令

在本技能根目录运行下面的命令。Python 工具依赖见 `requirements.txt`。缺少依赖时，可在项目虚拟环境中运行 `python -m pip install -r requirements.txt`。用户仅授权读取时，先完成能手工核验的部分。

第一次试用可从技能目录执行 `python tests/check_cli.py ../skill-maker-check-001`，它会在全新的兄弟目录保存这次的实际结果。

创建新技能时，下面的命令把草稿和 ZIP 放在工坊目录外。先运行第一条，在新技能中补全业务规则、输入和验收用例，再运行后面的检查和打包命令。

```text
python scripts/init_skill.py meeting-actions --path ../skill-maker-work/drafts --display-name 会议待办 --mode lite --target doubao
python scripts/validate_skill.py ../skill-maker-work/drafts/meeting-actions --json
python scripts/lint_description.py ../skill-maker-work/drafts/meeting-actions
python scripts/score_skill.py ../skill-maker-work/drafts/meeting-actions --format json
python scripts/run_acceptance.py ../skill-maker-work/drafts/meeting-actions --json
python scripts/audit_all.py ../skill-maker-work/drafts --format json
python scripts/package_skill.py ../skill-maker-work/drafts/meeting-actions ../skill-maker-work/meeting-actions.zip --profile standard
```

初始化只提供待编写的骨架。填入本任务的步骤、正反例和验收规则，完成后再执行检查。存档复核可重复运行。要验证本轮结果，先用 `run_acceptance.py SKILL --start-run NEW_DIR` 建立新的运行目录，用真实入口生成结果，再使用 `--run-dir NEW_DIR --require-run --json` 验收。本体自检可直接运行 `python tests/check_cli.py NEW_DIR`，它将新建临时技能并验证七种正常或错误结果。执行第三方技能前先审阅脚本和写入目标。

## 输出契约

创建和改造时交付可导入的技能目录、调用示例、依赖以及本轮证据。评审时按影响从大到小列出文件位置、复现输入、预期、实际和建议。批量审计时逐包显示出错环节。将静态得分、独立功能测试和宿主实测分别记录；标明测试使用的宿主和版本，保留失败记录供下一轮复查。

**失败处理**　校验报错先修复再评分。源数据缺失时标注“未提供”；统计结论从原表重算，摘要中的时间、负责人和承诺须能在原文定位。验收条件拼错、结果过期或待人工判断时，结果保持未通过或待验证。对同一问题反复修复仍无改善时，报告当前证据和具体阻碍。

## 验证清单

- [ ] 用正常入口完成至少一个本轮样例，并用独立输入复核可计算事实。
- [ ] 一个有针对性的错误样例能使检查失败；涉及覆盖时已验证原文件和恢复办法。
- [ ] 变更触发描述时同时测试应触发和相邻的非触发请求。跨平台交付分别记录格式通过、客户端识别、显示名和实际调用。
- [ ] 声称升级改善效果时，用同一批输入比较旧版、新版或未启用技能的基线，给出实际差异及样本数。
