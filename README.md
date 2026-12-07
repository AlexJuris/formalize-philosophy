# formalize-philosophy

A single-model skill for formalizing philosophical arguments and checking the resulting logic with Z3. It reconstructs Chinese or English arguments as an auditable propositional-logic or first-order-logic IR, preserves source evidence, checks formal validity, and reports semantic uncertainties instead of presenting a solver result as proof of fidelity.

[中文说明](#中文说明) · [License](#license) · [Design references](NOTICE.md)

## Why this skill?

A formal argument can be valid while its natural-language reconstruction is wrong. This project keeps three questions separate:

1. **Reconstruction:** Does the source text support this reading?
2. **Formal validity:** Do the formalized premises entail the formalized conclusion?
3. **Truth:** Are the premises actually true?

`VALID` answers only the second question, for the exact formulas supplied to the solver.

## Features

- **Source-anchored reconstruction:** explicit and textually implicit claims require verbatim source evidence; contextual and analyst-added premises are disclosed.
- **Deterministic parsing:** a deliberately small Unicode grammar rejects undeclared symbols, free variables, arity errors, unsupported operators, and ambiguous quantifier scope.
- **Propositional and first-order logic:** supports predicates, functions, equality, and nested quantifiers in an unsorted, non-empty domain.
- **Z3 checks:** validity, countermodels, premise consistency, tautological conclusions, vacuous validity, and direct premise–conclusion repetition.
- **Bounded countermodel search:** when the general solver returns `UNKNOWN`, a finite-domain search may find a real countermodel; failure to find one is never promoted to `VALID`.
- **Logic routing:** modal, deontic, epistemic, higher-order, many-sorted, empty-name, and other unsupported structures are flagged rather than flattened into FOL.
- **Single-model semantic review:** checks omission, strengthening, weakening, quantifier scope, negation, conditionals, reference, hidden premises, existential commitments, and circularity.
- **No external model API:** the runtime workflow is single-model; deterministic checks run locally apart from optional dependency installation.

## Download

Download `formalize-philosophy.skill` from the [Releases page](https://github.com/AlexJuris/formalize-philosophy/releases) and import it through your client's skill-import flow. The same archive is also included at the repository root.

The source skill is in [`formalize-philosophy/`](formalize-philosophy/).

## Example prompts

```text
Formalize this philosophical argument, check whether it is valid, and explain any countermodel: [argument]
```

```text
Compare these two readings of the argument. Formalize each reading separately and do not add a premise merely to make it valid.
```

```text
Identify whether this argument requires modal, deontic, epistemic, or higher-order logic. If the backend cannot express it, stop at routing instead of forcing it into FOL.
```

## Dependency and regression tests

The checker uses `z3-solver`. Install it in an isolated Python environment if it is unavailable; do not modify the system Python.

```bash
cd formalize-philosophy/scripts
python -m unittest discover -s tests -v
```

The offline suite contains 22 tests covering 31 gold, planted-error, and routing scenarios, plus parser, IR, CLI, concurrency, and countermodel checks. It does not call an external model.

## Repository layout

```text
formalize-philosophy.skill       Installable release archive
formalize-philosophy/            Source skill
  SKILL.md                       Trigger and workflow
  references/                    IR, routing, fidelity, and output contracts
  scripts/                       Parser, validator, and Z3 checker
  NOTICE.md                      Attribution and design references
  LICENSE.txt                    CC BY-NC-SA 4.0 legal text
```

## Limitations

- The deterministic backend currently checks only propositional logic and unsorted FOL.
- It does not measure inductive or abductive support strength.
- Direct syntax-tree repetition is only a circularity warning, not a complete circular-argument detector.
- Single-model review is not independent verification and cannot exclude systematic omissions.
- Solver timeout or `UNKNOWN` does not establish validity or invalidity.

## Attribution and design references

The implementation was developed independently around a new IR and checker, while drawing on publicly documented design ideas from logic-reasoning-skills, Logic-LLM, nl2logic, roundtrip-autoformalization, Argdown, LogiKEy, Naproche, and Attempto. See [NOTICE.md](NOTICE.md) for attribution, licensing, and the specific changes made here. No endorsement by those authors or projects is implied.

## License

Released under [Creative Commons Attribution–NonCommercial–ShareAlike 4.0 International](LICENSE.txt). Provide appropriate attribution, indicate changes, and share adaptations under the same license. Commercial use is outside the permissions granted by this license.

---

## 中文说明

`formalize-philosophy` 是一个**单模型**哲学论证形式化与机器校验 skill。它将中文或英文论述重构为可审计的命题逻辑或一阶逻辑 IR，保留原文证据，用 Z3 检查形式有效性，并明确报告语义不确定性，而不是把求解器结果包装成“忠实性证明”。

### 核心原则

本流程严格区分三个问题：

1. **重构：** 原文是否支持这种解释？
2. **形式有效性：** 形式化后的前提是否蕴涵形式化后的结论？
3. **事实真实性：** 前提在现实中或理论上是否为真？

`VALID` 只回答第二个问题，而且只适用于实际交给求解器的公式。

### 主要功能

- **原文锚定：** 明示和文本隐含主张必须提供逐字引文；语境补充与分析者新增前提单独披露。
- **确定性解析：** 拒绝未声明符号、自由变量、元数错误、不支持的运算符和含糊量词辖域。
- **命题逻辑与一阶逻辑：** 支持谓词、函数、等式和嵌套量词；当前采用未分类、非空论域。
- **Z3 校验：** 检查有效性、反模型、前提一致性、重言结论、空洞有效和结论直接重复前提。
- **有界反模型搜索：** 一般求解返回 `UNKNOWN` 时可搜索有限论域；找不到反模型不会被误判为 `VALID`。
- **逻辑路由：** 模态、道义、认识论、高阶、多类、空名等结构不会被强行压成一阶逻辑。
- **单模型语义复核：** 检查遗漏、加强、削弱、量词与否定辖域、条件方向、指代、隐含前提、存在承诺和循环嫌疑。
- **无需外部模型 API：** 运行流程是单模型的；除可选依赖安装外，确定性校验在本地完成。

### 下载与使用

从 [Releases 页面](https://github.com/AlexJuris/formalize-philosophy/releases)下载 `formalize-philosophy.skill`，通过客户端的 skill 导入流程安装。仓库根目录也保存了同一压缩包，源码位于 [`formalize-philosophy/`](formalize-philosophy/)。

示例指令：

```text
形式化这段哲学论证，检查其有效性；如果无效，请解释反模型：[论述]
```

```text
分别形式化这两种读法并比较结果。不要为了得到有效而偷加前提。
```

```text
判断这段论证是否需要模态、道义、认识论或高阶逻辑；如果当前后端不能表达，就停在路由，不要硬压成 FOL。
```

### 依赖与测试

校验器使用 `z3-solver`。缺少后端时，请在隔离 Python 环境中安装，不要修改系统 Python。

```bash
cd formalize-philosophy/scripts
python -m unittest discover -s tests -v
```

离线套件包含 22 组测试，覆盖 31 个标准答案、植入错误和逻辑路由场景，以及解析器、IR、CLI、并发和反模型检查；测试不调用外部模型。

### 能力边界

- 当前确定性后端只检查命题逻辑和未分类一阶逻辑。
- 不衡量归纳或溯因论证的支持强度。
- 语法树直接重复只是循环嫌疑警告，不是完整的循环论证检测器。
- 单模型复核不是独立验证，不能排除系统性遗漏。
- 求解超时或 `UNKNOWN` 既不能证明有效，也不能证明无效。

### 来源与许可证

本项目围绕新的 IR 和校验器独立实现，同时参考了 logic-reasoning-skills、Logic-LLM、nl2logic、roundtrip-autoformalization、Argdown、LogiKEy、Naproche 和 Attempto 的公开设计思路。具体署名、许可证和修改说明见 [NOTICE.md](NOTICE.md)；这些署名不表示相关作者或项目为本实现背书。

项目采用 [CC BY-NC-SA 4.0](LICENSE.txt)。使用时须适当署名、说明修改，并以相同许可证共享改编内容；商业使用不在本许可证授予的范围内。
