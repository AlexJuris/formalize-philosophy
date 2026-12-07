---
name: formalize-philosophy
description: 单模型哲学论证形式化与机器校验。将中文或英文论述重构为可审计的命题逻辑或一阶逻辑 IR，核验原文证据、量词与辖域、隐含前提和歧义，并用 Z3 检查演绎有效性、反模型、前提一致性、重言结论及循环嫌疑。用于“形式化这段哲学论证”“检验这个推理是否有效”“比较两种形式化”“寻找论证反例”“分析必然、应当、知道等逻辑结构”等任务。模态、道义、认识论、高阶及多类逻辑只做识别和路由，不强行压成 FOL；语义结论是证据约束的置信报告，不是绝对忠实性证明。
---

# 单模型哲学论证形式化与校验

## 守住三条边界

- 区分**原文是否支持该重构**、**公式是否演绎有效**、**前提在事实上是否为真**。不得相互替代。
- 让求解器裁决形式关系，让原文证据与具体反例支持语义判断。不得用语言模型自评代替形式校验。
- 把语义结果写为单模型审计下的置信报告，而非忠实性证明。明确保留误判、遗漏和未决歧义的可能。

## 1. 保存原文并重构论证

1. 将收到的论述逐字保存为工作区中的 UTF-8 `source.txt`；不要悄悄润色、补句或调整标点。
2. 读取 [argument-ir.md](references/argument-ir.md)，独立写出 `formalization.json`。
3. 先识别前提、结论和来源，再选择逻辑，再声明符号，最后写公式。不得为了得到 `VALID` 偷加前提。
4. 为 `explicit` 与 `implicit-textual` 主张复制原文逐字证据；把语境补充和分析者新增前提明确标为 `implicit-contextual` 或 `analyst`。
5. 记录会改变公式或有效性的替代读法。若歧义尚未解决，保留多个候选，不擅自选择最容易有效的读法。
6. 遇到模态、道义、认识论、高阶、多类或其他当前后端不能表达的结构时，读取 [logic-router.md](references/logic-router.md) 并路由；不要硬压成 FOL。

## 2. 执行确定性校验

下列命令中的 `<skill>` 指本技能目录的绝对路径，`<work>` 指本次任务工作区。

```bash
python "<skill>/scripts/check_argument.py" \
  --source "<work>/source.txt" \
  --argument "<work>/formalization.json" \
  --output "<work>/machine_check.json"
```

该命令同时校验 IR、来源引文、符号声明和公式语法，再调用 Z3。无需外部模型 API。

- 若缺少 `z3`，在当前工作区的隔离 Python 环境安装 `z3-solver`，并用该环境的 Python 重跑；不要修改系统 Python。
- 若状态为 `UNRESOLVED`，先修正 IR、语法或逻辑路由；不要把后端缺失误报为论证无效。
- 若状态为 `UNKNOWN`，如实保留；可增大 `--timeout-ms` 或 `--max-finite-domain` 后重试一次，但不得把超时或搜不到反模型写成 `VALID`。
- 若状态为 `INVALID`，检查并展示反模型；它只否定当前公式化的演绎关系，不自动否定所有合理的原文重构。
- 单独报告 `INCONSISTENT`、重言结论、`vacuous_valid`、`circularity_suspect`、`NON_EXPLICIT_PREMISES` 与 `NON_EXPLICIT_CONCLUSION`，即使总状态为 `VALID` 也不能省略这些警告。存在补充成分时，明确机器结果只适用于该重构。

## 3. 执行单模型语义复核

读取 [fidelity-checks.md](references/fidelity-checks.md)，从原文重新检查当前 IR，而不是只为自己已有结论寻找理由。

1. 依次检查遗漏、无依据加强或削弱、来源混淆、逻辑误选、符号换义、量词与否定辖域、指代、隐含前提、存在承诺和循环。
2. 每项实质批评至少给出原文逐字证据或一个具体反例；没有证据的偏好不得当成错误。
3. 优先修复最早出错阶段及其下游，保留未受影响的部分。不要为了获得 `VALID` 而改写原意。
4. 对关键替代读法分别写出公式并运行机器校验；若无法合理消歧，并列呈现结果或标为 `UNRESOLVED`。
5. 修订后重新执行第 2 步。最多两轮语义复核；仍有依据的疑问写入未决事项，不用反复自评制造确定感。
6. 明确标注复核范围为“单模型”。自我复核不是独立验证，也不能排除系统性遗漏。

## 4. 合并并交付报告

读取 [output-contract.md](references/output-contract.md)，给出：

1. 原文论证重构及逐字证据。
2. 逻辑选择、符号表、前提与结论公式。
3. 机器状态、前提一致性、重言与循环警告；无效时给出可读反模型。
4. 语义复核发现、局部修订与仍未解决的问题。
5. 单模型审计下的语义置信等级及其证据；不得由 `VALID` 直接推出高置信。
6. 替代读法及当前逻辑后端的边界。

用户不熟悉哲学验证时，直接解释关键反例和判断依据，不把核验工作重新交给用户。只有在不同读法会实质改变交付且无法并列呈现时，才请求用户选择。

## 资源导航

- 写或修改 IR、公式、符号表时：读 [argument-ir.md](references/argument-ir.md)。
- 判断该用哪种逻辑、是否应停止形式化时：读 [logic-router.md](references/logic-router.md)。
- 执行语义复核、处理歧义与评价置信时：读 [fidelity-checks.md](references/fidelity-checks.md)。
- 解读机器 JSON 或撰写最终报告时：读 [output-contract.md](references/output-contract.md)。

## 开发回归

修改脚本后，在技能 `scripts` 目录运行：

```bash
python -m unittest discover -s tests -v
```

离线套件包含 31 个标准答案、植入错误与路由场景，以及 IR、CLI 和反模型单元测试。常规回归不访问网络、不调用外部模型。
