# formalize-philosophy v1.0.0

First public release of the single-model philosophical-argument formalization and validation skill.

## Highlights

- Source-anchored argument reconstruction with explicit provenance labels.
- Propositional-logic and first-order-logic Unicode parser.
- Deterministic Z3 validity, consistency, tautology, vacuity, repetition, and countermodel checks.
- Routing for modal, deontic, epistemic, higher-order, many-sorted, and other unsupported structures.
- Structured single-model semantic review with explicit confidence limits.
- Eleven-file installable `.skill` archive with attribution and full license text.

## Verification

- 22/22 offline tests passed in both the source directory and a fresh archive extraction.
- Archive and source file manifests match.
- No external model API is required by the runtime workflow.

SHA-256:

```text
7161323319c55f66df0864548fb7eb1c56e9d19f9d813fb240625e7e7bde4213
```

`VALID` applies only to the submitted formulas. It does not prove that the reconstruction is faithful or that its premises are true.

## 中文

首个公开发布版本，提供单模型哲学论证形式化与校验 skill。

主要内容包括原文证据与来源标签、命题／一阶逻辑解析器、Z3 确定性校验与反模型、非经典逻辑路由，以及带明确置信边界的单模型语义复核。

发布包共 11 个文件，包含署名说明和完整许可证。源码目录及发布包全新解压副本均通过 22／22 组离线测试。

`VALID` 只适用于提交给求解器的公式，不能证明形式化忠于原文，也不能证明前提为真。
