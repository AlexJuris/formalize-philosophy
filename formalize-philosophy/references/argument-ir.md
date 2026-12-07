# Argument IR 与公式语法

## 1. 形式化对象

`formalization.json` 直接保存下列对象。校验器也兼容把同一对象放在 `data` 字段中的通用工件包装。

```json
{
  "status": "formalized | needs_different_logic | not_an_argument | unresolved",
  "argument_type": "deductive | inductive | abductive | conceptual | mixed | non_argument",
  "premises": [
    {
      "id": "P1",
      "text": "重构后的前提",
      "provenance": "explicit | implicit-textual | implicit-contextual | analyst",
      "evidence": ["原文逐字子串"]
    }
  ],
  "conclusion": {
    "text": "重构后的结论",
    "provenance": "explicit",
    "evidence": ["原文逐字子串"]
  },
  "logic": {
    "system": "propositional | fol | modal | deontic | epistemic | higher-order | other | unresolved",
    "reason": "选择该逻辑的理由"
  },
  "signature": [
    {"symbol": "Human", "kind": "predicate", "arity": 1, "meaning": "x 是人"},
    {"symbol": "s", "kind": "constant", "arity": 0, "meaning": "苏格拉底"}
  ],
  "formulas": [
    {"id": "P1", "expression": "∀x (Human(x) → Mortal(x))"},
    {"id": "C", "expression": "Mortal(s)"}
  ],
  "assumptions": ["论域、指称或语义假设；没有则空数组"],
  "alternative_readings": [
    {"description": "另一合理读法", "impact": "对形式化或有效性的影响"}
  ],
  "notes": ["尚未解决的问题；没有则空数组"]
}
```

## 2. 字段约束

- `formalized`：至少一条前提和一个结论；前提使用唯一的 `P1`、`P2`……；`formulas` 必须且只能覆盖所有前提 ID 与 `C`。
- `not_an_argument`：允许 `premises: []`、`conclusion: null`、`formulas: []`。描述、感叹或单纯疑问不强行改成论证。
- `needs_different_logic`：无法可靠给出公式时记录所需逻辑与原因；当前机器检查器返回 `UNRESOLVED`，不猜测公式语义。若能给出示意公式，可用 `formalized`＋相应非 FOL 逻辑类型并填完整公式，但仍会得到 `UNSUPPORTED_LOGIC`，不得声称已机检。
- `unresolved`：用于实质歧义或重构未完成；在 `alternative_readings` 与 `notes` 中保留候选及障碍。
- `explicit`：原文明确说出。`implicit-textual`：可由原文语法、指代或连接关系直接恢复。两者均须非空逐字证据。
- `implicit-contextual`：依赖未写出的背景。`analyst`：分析者额外补充。后两者可用空证据，但必须单独披露，不能冒充原文。
- `argument_type` 为归纳或溯因时，`VALID` 仅描述所提取公式的演绎关系，不测量支持强度。

## 3. 符号表

| kind | arity | 含义 | 示例 |
|---|---:|---|---|
| `proposition` | 0 | 不再拆分的命题 | `P` |
| `constant` | 0 | 个体常量 | `socrates` |
| `predicate` | ≥ 1 | 谓词或关系 | `Human(x)`、`Read(x,y)` |
| `function` | ≥ 1 | 从个体到个体的函数 | `father(x)` |
| `sort` | 0 | 类型声明；当前 Z3 后端不支持 | `Person` |

- 符号名须以 Unicode 字母或 `_` 开头，后续只能包含字母、数字或 `_`；与公式词法规则一致。含空格、连字符或 `!` 的名称会在 IR 校验时被拒绝，即使暂未用于公式。
- 只声明真正使用的符号，不重复声明；变量由量词绑定，**不要**把 `x`、`y` 写进符号表。
- 当前后端采用未分类经典一阶逻辑。出现 `sort` 会返回 `UNSUPPORTED_SORTS`，不会暗中猜成未分类 FOL。
- 采用非空论域，常量全程有指称。空名、部分函数或自由逻辑需求应标为其他逻辑或未决，不可忽略。
- 用 `meaning` 固定每个符号在全论证中的含义，避免同一符号中途换义。

## 4. 公式文法

仅接受 Unicode 运算符：

```text
公式   ::= 等价
等价   ::= 蕴涵 (↔ 蕴涵)*
蕴涵   ::= 析取 [→ 蕴涵]              # 右结合
析取   ::= 合取 (∨ 合取)*
合取   ::= 一元 (∧ 一元)*
一元   ::= ¬ 一元 | 量词 | 原子
量词   ::= (∀ | ∃) 变量 一元           # 复杂辖域必须加括号
原子   ::= 命题 | 谓词(项,...) | 项 = 项 | (公式)
项     ::= 常量 | 变量 | 函数(项,...)
```

- 支持 `∀ ∃ ¬ ∧ ∨ → ↔ = ( ) ,` 与空白；不接受 `->`、`!`、`[]`、`{}`、λ 或模态方块。
- 量词只绑定紧随其后的一个一元公式。写 `∀x (P(x) → Q(x))`，不要写 `∀x P(x) → Q(x)`；后者会暴露自由变量并被拒绝。
- 若量词变量后直接跟谓词名，使用空白分隔：写 `∃x P(x)`，不要写 `∃xP(x)`。写 `∃x(P(x))` 也可以。
- 嵌套量词写 `∀x ∃y R(x,y)`；每个复杂辖域仍须加括号。
- 等式两侧必须都是项。函数等式可写 `f(a) = f(b)`；命题等价用 `P ↔ Q`，不要写 `P = Q`。
- 不允许自由变量、未声明符号、错误元数、把命题当个体、把函数当谓词或把变量当函数。
- 检查器拒绝问题公式，不自动补括号、改名或修正量词。

## 5. 量词方向示例

原文：“每位哲学家都读过至少一本书。因此，有一本书，每位哲学家都读过它。”

```json
{
  "symbol": "Read", "kind": "predicate", "arity": 2, "meaning": "第一个参数读过第二个参数"
}
```

```text
P1: ∀x (Philosopher(x) → ∃y (Book(y) ∧ Read(x,y)))
C:  ∃y (Book(y) ∧ ∀x (Philosopher(x) → Read(x,y)))
```

`P1` 允许不同哲学家读不同书，`C` 要求共同读物。二者方向不可交换；该形式论证应由求解器给出反模型。若把 P1 写成 C，则属于语义加强，即使机器得到 `VALID` 也没有证明忠于原文。

## 6. 单模型修订约束

保留初稿及其机器报告。复核时逐项记录具体问题、最早出错阶段、原文证据或反例、局部修改和仍未解决的歧义。不要把自我复核包装成独立审查。

修订后的对象仍执行同一引文、IR 和机器校验；每次有效候选都应有对应的 `machine_check.json`，避免把旧公式结果误贴到新公式上。
