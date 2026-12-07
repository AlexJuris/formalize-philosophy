# Kripke: necessity of identity / 克里普克：必然同一性

## English

**Schematic reconstruction, not a verbatim Kripke quotation:**

> Hesperus is identical with Phosphorus. If Hesperus is identical with Phosphorus, then necessarily Hesperus is identical with Phosphorus. Therefore, necessarily, Hesperus is identical with Phosphorus.

The IR uses `status: needs_different_logic`, `logic.system: modal`, and no fabricated FOL formula.

**Actual checker result:** `UNRESOLVED`, diagnostic `ROUTE_REQUIRED`, with `route_to: modal`. See [the generated report](machine_check.json).

This is a successful boundary check, not a failed validity proof. A serious treatment must state its assumptions about rigid designation and the intended necessity operator. Deleting “necessarily” merely to obtain an FOL result would change the argument.

Background: [SEP, “Rigid Designators”](https://plato.stanford.edu/entries/rigid-designators/) and [SEP, “The Epistemology of Modality”](https://plato.stanford.edu/entries/modality-epistemology/).

## 中文

**示意性重构，不是克里普克逐字引文：**

> 昏星与晨星同一。如果昏星与晨星同一，那么昏星必然与晨星同一。因此，昏星必然与晨星同一。

IR 使用 `status: needs_different_logic`、`logic.system: modal`，不伪造 FOL 公式。

**实际校验结果：** `UNRESOLVED`，诊断为 `ROUTE_REQUIRED`，且 `route_to: modal`。详见[机器生成的报告](machine_check.json)。

这是一次成功的边界检查，而不是有效性证明失败。严肃的处理必须说明关于刚性指称及所采用必然性算子的假设。为了得到 FOL 结果而删除“必然”，只会改变原论证。
