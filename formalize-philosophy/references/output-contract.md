# 输出契约

## 1. 机器校验 JSON

`check_argument.py` 输出 `argument-check/v1`。公共校验入口使用进程内可重入锁串行化 Z3 调用，避免默认全局 context 在多线程下崩溃；不同进程仍可独立运行。

```json
{
  "schema_version": "argument-check/v1",
  "status": "VALID | INVALID | UNKNOWN | UNRESOLVED",
  "source_sha256": "...",
  "input_sha256": "...",
  "argument_type": "deductive",
  "logic_system": "fol",
  "backend": {"name": "z3", "version": "...", "available": true},
  "premises_consistency": "CONSISTENT | INCONSISTENT | UNKNOWN",
  "conclusion_tautology": true,
  "vacuous_valid": false,
  "circularity_suspect": false,
  "direct_repetition_of": [],
  "supplemented_premises": [{"id": "P2", "provenance": "implicit-contextual"}],
  "supplemented_conclusion": null,
  "countermodel": null,
  "diagnostics": [],
  "fidelity": {
    "status": "UNRESOLVED",
    "confidence": "not_assessed",
    "note": "机器不评估自然语言忠实性"
  }
}
```

实际报告还可能包含：

- `entailment_query`：固定为 `P1 ∧ … ∧ Pn ∧ ¬C`。
- `solver_result`：一般求解器的 `sat`、`unsat` 或 `unknown`。
- `countermodel_search`：一般求解未定时的有限论域搜索记录，包括每个论域大小的结果与是否找到模型。
- 诊断中的 `route_to`、`formula_id`、`position`：逻辑路由或公式错误定位。

## 2. 状态解释

| 状态 | 可以断言 | 不可以断言 |
|---|---|---|
| `VALID` | 在当前逻辑、签名和公式下，不存在前提全真而结论假的模型 | 形式化忠实、前提为真、原论证唯一读法有效 |
| `INVALID` | 找到至少一个前提全真且结论假的反模型 | 原文任何合理解释都无效、归纳论证没有支持力 |
| `UNKNOWN` | 求解器未能决定，有界搜索也未解决 | 无效、有效、存在或不存在反模型 |
| `UNRESOLVED` | IR、证据、语法、依赖或逻辑路由尚未满足检查条件 | 已得到任何形式有效性结论 |

`UNRESOLVED` 是流程或输入未解决；`UNKNOWN` 是已提交形式问题后求解未定。两者都不能改写成 `INVALID`。

## 3. 必须单列的警告

- `premises_consistency: INCONSISTENT`：前提不能同时为真。
- `vacuous_valid: true`：因前提不一致而爆炸式有效，不是实质支持。
- `conclusion_tautology: true`：结论自身为重言式，前提对有效性没有实质贡献。
- `circularity_suspect: true`：结论与至少一条前提的语法树完全相同；`direct_repetition_of` 给出 ID。它只是循环嫌疑检查，不是完整循环论证检测器。
- `NON_DEDUCTIVE_ARGUMENT`：形式状态不衡量归纳或溯因强度。
- `supplemented_premises`：列出 `implicit-contextual` 与 `analyst` 前提。存在这些前提时给出 `NON_EXPLICIT_PREMISES` 警告；机器结果只适用于补充版重构，不能冒充原文明示版结果。
- `supplemented_conclusion`：结论为 `implicit-contextual` 或 `analyst` 时记录其来源，并给出 `NON_EXPLICIT_CONCLUSION`；不得把重构出的结论冒充原文明示结论。

即使报告为 `VALID`，只要存在上述警告，摘要就必须明确展示。

## 4. 反模型

反模型可包含：

- `domain`：论域元素。
- `constants`：常量指称。
- `propositions`：命题赋值。
- `predicates` / `functions`：参数到真值或个体值的表。
- `tables_truncated`：表格是否因输出上限被截断。
- `evaluation`：在展示的有限结构上逐式复核得到的前提和结论真值；不能确定时为 `null`。

当一般求解返回 `unknown` 时，后端会依次搜索 1 至 `--max-finite-domain` 元论域。找到有限模型足以判 `INVALID`；没找到只保持 `UNKNOWN`，因为可能只存在更大的反模型，也可能论证实际有效。有限论域上的 `unsat` 绝不提升为一般 `VALID`。

面向非专业用户，将表格翻译成具体情形。例如两个哲学家分别读两本不同的书，比只贴 Z3 表达式更清楚。不要虚构模型中没有的名称或事实。

## 5. 最终报告结构

```markdown
# 哲学论证形式化与校验报告

## 结论摘要
- 重构结论：……
- 形式检查：VALID / INVALID / UNKNOWN / UNRESOLVED
- 语义忠实置信：high / medium / low / unresolved
- 关键警告与未决问题：……

## 原文重构
| ID | 类型 | 内容 | 来源 | 原文证据 |

## 逻辑与公式
- 逻辑选择及理由：……
- 论域和语义假设：……
- 符号表：……
- P1…、C：……

## 机器校验
- 求解状态与依据：……
- 一致性、重言、循环检查：……
- 反模型及自然语言解释（若有）：……

## 单模型语义复核
- 复核范围：单模型
- 最早发现的问题：……
- 证据、反例与局部修订：……
- 未决歧义与审计边界：……

## 替代读法与边界
- 读法、公式及各自结果：……
- 当前不能裁决的问题：……
```

## 6. 摘要措辞

使用限定准确的句子：

- “这份 FOL 形式化经 Z3 判定为 `INVALID`，并找到如下反模型。”
- “单模型复核未发现高严重度语义问题，关键证据和反例如下；这不是独立验证或忠实性证明。”
- “该论证仅在加入分析者补充前提 P3 后有效；P3 并非原文明示。”
- “当前文本涉及模态辖域，已路由为 `UNRESOLVED`，未把 `□P` 偷换成 `P`。”

避免：

- “AI 已证明这段哲学论述绝对正确。”
- “模型完成自审，所以形式化必然忠实。”
- “求解器超时，所以推理不成立。”
- “形式论证有效，所以前提都真实。”
