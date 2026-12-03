# 设计依据

包结构参照 [Agent Skills 公开规范](https://agentskills.io/specification)。跨平台兼容性以官方参考校验和目标宿主分别记录。平台专属显示、隐式选择和脚本权限需要对应客户端支持。

对照评测参照 [Anthropic Skill Creator](https://github.com/anthropics/skills/tree/main/skills/skill-creator)。在隔离工作区让相同模型分别用无技能、旧版或新版处理同一输入，比较可观察结果。每次保存输入、输出、版本、耗时和判定依据；正式报告给出样本数。不同模型或不同权限的结果单独标注。
