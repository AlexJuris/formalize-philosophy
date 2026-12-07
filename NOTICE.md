# 来源与许可说明

`formalize-philosophy` 以 Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International（CC BY-NC-SA 4.0）发布。完整条款见 [LICENSE.txt](LICENSE.txt)，许可证页面为 <https://creativecommons.org/licenses/by-nc-sa/4.0/>。

SPDX-License-Identifier: CC-BY-NC-SA-4.0

本文件记录公开设计参考以及本项目的修改和新增内容。任何署名都不表示相关作者或项目对本实现提供背书。

## 主要设计参考

### logic-reasoning-skills

- 项目：`Halfofthesky/logic-reasoning-skills`，尤其是 `argument-analyst`、`formal-logic-solver` 与 `fallacy-detector`。
- 来源：<https://github.com/Halfofthesky/logic-reasoning-skills>
- 版权通知：Copyright (c) 2026 Stanislav Lozinskiy。
- 原许可：CC BY-NC-SA 4.0，<https://creativecommons.org/licenses/by-nc-sa/4.0/>。
- 参考内容：论证重构、前提来源区分、慈善修补的边界、形式逻辑检查与语义分析分工。
- 修改与新增：重新设计统一 JSON IR 和逐字引文约束；新增 Unicode 命题逻辑／一阶逻辑解析器、Z3 确定性校验、反模型复核、非经典逻辑路由、单模型语义复核协议及新的回归测试。
- 实现说明：本项目的文档、解析器、校验器和测试围绕上述新 IR 独立编写，未复制该仓库的源代码或测试数据。

## 其他公开设计参考

以下项目仅作为方法与设计参考；当前包未纳入其源代码或数据。其各自许可证不因本说明而改变。

- `teacherpeterpan/Logic-LLM`：自然语言到符号形式、确定性求解器及错误反馈修订。Copyright (c) 2023 Liangming Pan；MIT License。<https://github.com/teacherpeterpan/Logic-LLM>
- `peng-gao-lab/nl2logic`：AST 引导与确定性编译到 Z3。Copyright (c) 2026 Rizky Ramadhana Putra；MIT License。<https://github.com/peng-gao-lab/nl2logic>
- `daneshvar-amrollahi/roundtrip-autoformalization`：最早出错阶段诊断与局部修复。Copyright (c) 2026 Daneshvar Amrollahi, Jerry Lopez, Clark Barrett；MIT License。当前包没有实现完整往返等价。<https://github.com/daneshvar-amrollahi/roundtrip-autoformalization>
- `argdown/argdown`：论证结构表达的背景参考。Copyright (c) 2017 Christian Voigt；MIT License。当前包未纳入论证图功能。<https://github.com/argdown/argdown>
- `cbenzmueller/LogiKEy`：逻辑多元化与非经典逻辑语义边界的方法参考。当前包未复制其理论文件或数据集，也未实现 HOL 语义嵌入。<https://github.com/cbenzmueller/LogiKEy>
- Naproche 与 Attempto：受控自然语言和证明检查的背景参考；当前包未纳入其受控语言或证明器实现。<https://github.com/Naproche/Naproche>，<https://attempto.ifi.uzh.ch/site/>

Z3 是可选外部 Python 依赖，不由本包捆绑分发；其许可由相应 `z3-solver` 发行包提供。
