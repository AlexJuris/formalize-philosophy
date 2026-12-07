# Agent platform guide / Agent 平台说明

`formalize-philosophy` uses the open **Agent Skills** layout: a `SKILL.md` with `name` and `description`, plus bundled `references/` and `scripts/`. Its frontmatter intentionally contains only the portable required fields.

本项目采用开放的 **Agent Skills** 目录结构：含 `name` 和 `description` 的 `SKILL.md`，以及随附的 `references/`、`scripts/`。为保持可移植性，frontmatter 只保留必要的通用字段。

## Support status / 支持状态

**Format compatibility is not the same as independent end-to-end certification.** Kimi Work and local Python + Z3 are verified by this project. The other directories below come from each host's official documentation; this project has not independently run its full workflow on those hosts.

**“格式兼容”不等于“本项目已在该平台完成端到端认证”。**Kimi Work 与本地 Python＋Z3 已由本项目验证。其他目录来自各平台官方文档，本项目尚未在这些平台独立运行完整流程。

| Host | Project-level directory | Personal directory | Status |
|---|---|---|---|
| **Kimi Work** | Import `formalize-philosophy.skill` through the client | — | **Verified**; source and packaged archive passed the offline suite |
| **Claude Code** | `.claude/skills/formalize-philosophy/SKILL.md` | `~/.claude/skills/formalize-philosophy/SKILL.md` | Agent Skills compatible; not independently certified here |
| **OpenAI Codex** | `.codex/skills/formalize-philosophy/SKILL.md` | `~/.codex/skills/formalize-philosophy/SKILL.md` | Agent Skills compatible; not independently certified here |
| **Cursor editor / CLI** | `.cursor/skills/formalize-philosophy/SKILL.md` | `~/.cursor/skills/formalize-philosophy/SKILL.md` | Agent Skills compatible; not independently certified here |
| **Gemini CLI** | `.gemini/skills/formalize-philosophy/SKILL.md` | `~/.gemini/skills/formalize-philosophy/SKILL.md` | Agent Skills compatible; not independently certified here |
| **GitHub Copilot coding agent** | `.github/skills/formalize-philosophy/SKILL.md` | `~/.copilot/skills/formalize-philosophy/SKILL.md` | Agent Skills compatible; not independently certified here |

For manual installation, copy the entire **`formalize-philosophy/` directory**, not just `SKILL.md`; the checker imports its sibling Python modules and the workflow reads its references. Host-specific symlink, repository, and discovery options may also be available—consult the current host documentation.

手动安装时应复制整个 **`formalize-philosophy/` 目录**，不能只复制 `SKILL.md`：校验器会导入同级 Python 模块，工作流也会读取 references。各主机可能另有符号链接、仓库和发现机制，请以当前官方文档为准。

## Runtime requirements / 运行要求

- Python 3.10+
- Permission to read the skill files and execute local Python scripts
- `z3-solver` installed in an isolated environment used by the host

```bash
python -m pip install -r requirements.txt
cd formalize-philosophy/scripts
python -m unittest discover -s tests -v
```

A hosted or browser-only agent must not be assumed to support local skill discovery or executable dependencies. If its sandbox cannot install and run `z3-solver`, the reconstruction guidance may still be readable, but the deterministic machine check is unavailable; this is **not** a validity result.

不能默认托管或纯网页 Agent 支持本地 skill 发现与可执行依赖。如果其沙箱无法安装并运行 `z3-solver`，重构规范或许仍可读取，但确定性机器校验不可用；这**不是**有效性判定。

## Official host documentation / 官方文档

- [Agent Skills specification](https://agentskills.io/specification)
- [Claude Code: Extend Claude with skills](https://code.claude.com/docs/en/skills)
- [OpenAI Codex: Build skills](https://developers.openai.com/codex/build-skills)
- [Cursor 2.4 changelog: Agent Skills](https://cursor.com/changelog/2-4)
- [Gemini CLI: Create skills](https://geminicli.com/docs/cli/creating-skills/)
- [GitHub Copilot: Add skills to the coding agent](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills)
