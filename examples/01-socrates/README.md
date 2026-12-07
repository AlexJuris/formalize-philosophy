# Socratic syllogism / 苏格拉底三段论

## English

**Source (textbook-style reconstruction, not a verbatim Aristotle quotation):**

> All humans are mortal. Socrates is human. Therefore, Socrates is mortal.

```text
P1: ∀x (Human(x) → Mortal(x))
P2: Human(s)
C:  Mortal(s)
```

**Actual checker result:** `VALID`; premises are `CONSISTENT`; the conclusion is not tautological and validity is not vacuous. See [the generated report](machine_check.json).

This basic case makes the universal quantifier's scope explicit. It also links every premise and conclusion to a verbatim substring in [source.txt](source.txt). The result validates the formulas, not the biological truth of the premises.

Background: [Stanford Encyclopedia of Philosophy, “Argument”](https://plato.stanford.edu/entries/argument/).

## 中文

**原文（教科书式重构，不是亚里士多德逐字引文）：**

> 所有人都会死。苏格拉底是人。因此，苏格拉底会死。

```text
P1: ∀x (Human(x) → Mortal(x))
P2: Human(s)
C:  Mortal(s)
```

**实际校验结果：** `VALID`；前提一致，结论不是重言式，有效性也不是由矛盾前提造成的空洞有效。详见[机器生成的报告](machine_check.json)。

这个基础实例明确写出全称量词的辖域，并把每个前提和结论关联到 [source.txt](source.txt) 中的逐字证据。机器结果只验证公式关系，不证明前提在生物学上为真。
