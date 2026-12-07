# Frege: Hesperus–Phosphorus / 弗雷格：晨星与昏星

## English

**Illustrative reconstruction, not a verbatim Frege quotation:**

> Hesperus is Phosphorus. Hesperus is visible in the morning. Therefore, Phosphorus is visible in the morning.

```text
P1: h = p
P2: MorningVisible(h)
C:  MorningVisible(p)
```

**Actual checker result:** `VALID`; the premises are consistent and the conclusion is not tautological. See [the generated report](machine_check.json).

This shows extensional substitution of identicals, while recording an essential limit: one cannot blindly perform the same substitution inside belief or knowledge contexts. Replacing `MorningVisible` with an epistemic operator changes the required logic and should trigger routing rather than another automatic `VALID`.

Background: [SEP, “Logic and Intensionality”](https://plato.stanford.edu/entries/logic-intensional/) and [SEP, “Names”](https://plato.stanford.edu/entries/names/).

## 中文

**示意性重构，不是弗雷格逐字引文：**

> 昏星就是晨星。昏星在早晨可见。因此，晨星在早晨可见。

```text
P1: h = p
P2: MorningVisible(h)
C:  MorningVisible(p)
```

**实际校验结果：** `VALID`；前提一致，结论不是重言式。详见[机器生成的报告](machine_check.json)。

该例展示外延语境下的等式替换，也记录了一个必要边界：不能在信念或知识语境中盲目进行同一替换。若把 `MorningVisible` 换成认识论算子，所需逻辑就会改变，应当触发路由，而不是再次自动给出 `VALID`。
