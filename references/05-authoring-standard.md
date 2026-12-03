# 技能包的格式和写法

包根放 `SKILL.md`，目录名与 `name` 一致。公开格式要求 `name` 和 `description`。选填字段为 `license`、`compatibility`、`metadata` 和实验性的 `allowed-tools`。扩展信息写在 `metadata`，值均为字符串。版权许可沿用原包或用户明确指定的许可。

```yaml
---
name: meeting-actions
description: 从会议纪要中提取待办、责任人和截止日期，用于会后跟进。
metadata:
  display_name: "会议待办"
  target: "doubao"
  version: "1.0.0"
  mode: "lite"
---
```

正文示例直接给“供应商报价还没收到，小杨跟一下”及对应输出“小杨｜跟进供应商报价｜未指定”。每项事实要可追溯；日期、联系人或预算缺失时沿用输出约定。

写明另一位执行者需要知道的决策。条件性规则放参考文档，使用指向实际文件的相对链接；入口里说明何时阅读。平台面板用相应的 agents 配置，名称保持一致。通用目标应能仅靠公开入口描述其能力。
