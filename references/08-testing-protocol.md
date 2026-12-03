# 验收与回归

先把任务契约写成能够区分正确与错误结果的用例，再运行目标技能。输入、预期答案、上次输出和本次输出分别存放。平台触发能力用真实会话观测，数据清洗、计算、文件转换优先用有确定答案的断言。

## 复核已有产物

用 `python scripts/run_acceptance.py <技能目录> --json` 检查随包用例。返回值 `evidence_mode: archived` 表示读取了已经存在的产物。退出码 0 表示这些产物满足文件中的检查。记录中的 `release_ready` 为 false。

## 检查本次生成结果

1. 把脱敏输入和根据输入独立编制的预期结果存到目标技能的 `tests/fixtures/`。先写定 `tests/acceptance.yaml`。
2. 运行 `python scripts/run_acceptance.py <技能目录> --start-run <全新的外部目录> --json`。保留返回的运行 ID。脚本要求使用新目录，并记录技能代码、用例和输入的内容指纹。
3. 实际调用目标技能或授权的业务脚本，读取这些输入，把输出直接写到新目录内的 `tests/outputs/`，路径与用例相同。需要测平台触发时，保存平台原始会话记录并填写下文的观测文件。
4. 运行 `python scripts/run_acceptance.py <技能目录> --run-dir <同一目录> --require-run --json`。所有声明的用例都通过时才返回 0。更改技能、输入或用例后需创建新一轮。运行目录用于区分输出来源；调用方仍需保存真实执行记录，产生方和模型身份由相应平台证明。

## 用例字段

```yaml
skill: order-checklist
cases:
  - id: keep-order-id
    type: functional
    input: tests/fixtures/order.txt
    output: tests/outputs/checklist.md
    checks:
      - source_facts: ["订单 CN-1042"]
      - contains: ["待核对"]
      - forbidden: ["已付款"]
  - id: adjacent-request
    type: trigger_negative
    query: "帮我翻译这份通知"
    should_trigger: false
```

ID 在同一份计划中唯一，使用字母、数字、连字符或下划线。路径用正斜杠、相对根目录。功能用例需要 `output` 和非空 `checks`。每条断言使用一个键。

计划顶层可写 `skill`、`version`、`cases`、`scope` 和 `required_case_types`。各类用例共用 `id`、`type` 和可选的 `input`。功能用例另用 `output` 和 `checks`，触发用例另用 `query` 和 `should_trigger`，边界、冲突和回归用例另用 `query` 和 `expect`。省略 `type` 时按功能用例检查。

开轮、存档复核和本轮复核都会检查字段名。比如 `required_case_type` 少写末尾的 `s`，命令会返回非零退出码，指出拼错的字段和所在层级。要给计划或单条用例添加管理备注，可以写 `x-owner: 值班组` 等扩展项。`x-` 后以英文字母或数字开头，其余字符可用英文字母、数字、下划线、点和连字符。运行清单和验收 JSON 的 `extension_fields` 按位置列出扩展名，原始值保存在计划文件中。扩展仅作为备注，验收仍以规定字段和断言为准。

| 检查 | 值与判定 |
| --- | --- |
| `source_facts` | 非空字符串列表。逐条核验该事实同时出现在只读 `input` 和实际输出中。适用于编号、抄录、金额和固定结论。 |
| `equals_fixture` | 技能目录内独立预期文件的相对路径。逐字节比较，换行和编码参与比较。适用于固定格式、确定性转换及二进制结果。 |
| `sha256` | 预先从独立参考产物得到的 64 位十六进制摘要。 |
| `contains` / `forbidden` | 真实输出中应当出现或应当排除的非空字符串列表。 |
| `min_chars` / `regex` | 正整数长度下限或一个有效正则，适用于格式检查。 |
| `file_exists` | 同一产出根目录内应存在的文件。 |

用业务证据约束结论。例如区域转化率排名应根据原始转化数和线索数复算，据此写定排名断言。会议信息要逐项核对发言者、承诺和截止日期，未明确的填写待确认。长度或标题检查仅能证明结构。文本按 UTF-8 读取，支持 BOM。

## 真实观测

触发用例使用 `trigger_positive` / `trigger_negative`，用 `query` 保存原话。边界、冲突输入、回归等用例使用 `boundary`、`adversarial` 或 `regression`，提供 `input` 或 `query` 以及可判定的字符串 `expect`。把每次观测写入当前产出根目录的 `tests/evidence/<id>.json`。

```json
{
  "case": "adjacent-request",
  "run_id": "<本次运行 ID>",
  "observer": "<实际观察人或有记录的平台工具>",
  "actual": false,
  "transcript": "tests/evidence/adjacent-request-transcript.txt"
}
```

触发结果用布尔值，行为结果用与 `expect` 同口径的字符串。必须保留独立、非空的原始记录。缺少观测会返回待人工并阻断该轮。旧版只有“判定通过”文字的记录应补上原始依据后再复核。

## 平台效果与比较

`config/forge.config.yaml` 中，`defaults` 决定初始化时的目标和模式，`modes` 供结构校验器检查行数、资源数量和测试计划，`scoring` 控制静态评分类别与阈值，`security` 配置只读扫描。发布负责人按任务风险编写测试计划并在宿主内确认权限、调用效果和数据访问范围。

验收 JSON 用 `scope: declared_cases_only` 标明范围，`declared_case_types` 显示各类型实际声明数。例如只有一个功能用例时，`{"functional": 1}` 只支持该项功能的判断。计划还要证明触发、边界、错误回退或其他平台行为时，分别添加对应的正负例并保留实际运行记录。报告可声明的范围由这些用例和产出决定。

若项目约定每一类必须测试的数量，在验收计划顶层写入 `required_case_types: {functional: 1, trigger_positive: 2, trigger_negative: 1, boundary: 1}`。程序先检查类型和正整数下限，再逐项核验证据。缺任何一类或任一项未通过时，整个计划未通过。

用同一模型、同一输入和相同工具条件分别跑启用与禁用技能的会话。涉及调整旧版时可加入旧版作为第三组。为每组另开干净会话，交错运行顺序，保留会话 ID、耗时、工具调用、输出和错误。触发用例记录期望触发、实际触发及上下文中的候选技能。独立任务应覆盖真阳性、相邻负例、业务事实、缺输入与回退路径；用例数量随任务风险调整。

对两组使用相同、提前写定的业务判断和抽样人工复核。报告样本数、成功数、差值、变动范围和未测平台。一次运行只能证明该次结果。当前版本的 `release_ready` 只概括本轮声明用例的完成情况；综合级别还需结合结构检查、真实平台观测与对照运行。
