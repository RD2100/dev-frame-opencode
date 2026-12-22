# Dev-Frame OpenCode

**Agent Runtime 治理 Monorepo** — 证据优先、GPT 审查、fail-closed 的 AI 辅助软件工程流水线。

## 定位

- 为什么做：为 RD2100 Agent Runtime 建一条证据优先、GPT 终审、fail-closed 的 AI 辅助软件工程流水线：codegraph 提供本地代码知识图谱（MCP 就绪）→ ai-workflow-hub 是核心状态机（human_gate / executor / tester / fixer 四节点，支持 SADP TaskSpec）→ ai-workflow-hub-e2e 做端到端证据完整性与门禁测试（API 集成、完整性看门狗、模型验证、SHA256 签名）。（依据：本仓 README「子项目」「架构」段；docs/agent-runtime/operating-model.md）
- 给谁用：RD2100 Agent Runtime 的规划层与执行层 Agent —— Codex Goal Agent 拆解目标、派发 TaskSpec、评估 ExecutionReport；Claude Code Agent 接收自包含 TaskSpec 实现并回收证据；OpenCode 作为受限执行层。（依据：AGENTS.md「Default Development Process: Sub-Agent Dispatch」段）
- 什么算做成：smoke 5/5 PASS；748 测试通过（532 核心 + 216 端到端）；生产晋升授权、广域真实链路解锁、硬编码驱动替换授权完成；blocked 项按 P0–P15 顺序流水线逐项解锁。（依据：本 README「当前状态」段；CURRENT_ROUTE.json；DECISION_LEDGER.jsonl）
- 不做什么：不删除/移动/改名/覆盖历史证据；不自我宣称 accepted / unblocked / 生产晋升；未获单独授权不改生产源码；不解锁仍 blocked 的项；Phase 0-5 不装外部技能、不写 memory、不改 MCP 配置、不做 git 变更。（依据：HANDOFF.md §11；PRODUCTION_PROMOTION_CRITERIA.md「Explicit Non-Automatic Rule」；AGENTS.md「Hard Stops」「Phase 0-5 Boundary」段）

## 现在

- 状态：归档。仓内 README 记录的最近状态为生产晋升已完成、748 测试通过；仓库已被 GitHub archived（`gh api repos/RD2100/dev-frame-opencode` 核对 archived=true，pushed_at 2026-06-15）。仓内存放的是 M1–M3 + P0–P15 流水线治理框架与证据基线。
- 下一步：归档仓不继续演进；如需启用，先核对后继仓（仓内无据，待确认）与当前路由 CURRENT_ROUTE.json。
- 已知坑：① review_pack_flow 生成的清单计数需手工修正，否则 GPT 会卡 manifest/validation 计数不一致；② tools/ 未被 git 跟踪；③ GPT 偶读旧 ZIP，重跑前需重新拷贝文件；④ CDP 找不到发送按钮时回退键盘 Enter；⑤ 会话过长无响应时需换新会话或由用户转达；⑥ CodeGraph 有 2 个 Windows 平台门禁测试文件跳过（平台相关，非阻塞）。（依据：HANDOFF.md §8；CLAUDE.md「Known pre-existing issues」）

## 入口

- 时间线：[docs/时间线.md](docs/时间线.md)
- 资料索引：[docs/资料索引.md](docs/资料索引.md)
- 运行/验证：`python smoke_test.py`（一键验证三项目，结果写入 smoke_report.txt）；单独检查见本 README「快速开始」段
- 关键文档：[AGENTS.md](AGENTS.md)、[HANDOFF.md](HANDOFF.md)、[PRODUCTION_PROMOTION_CRITERIA.md](PRODUCTION_PROMOTION_CRITERIA.md)、[DECISION_LEDGER.jsonl](DECISION_LEDGER.jsonl)

## 当前状态

[![Smoke](https://img.shields.io/badge/smoke-5%2F5%20PASS-brightgreen)](smoke_report.txt)
[![Tests](https://img.shields.io/badge/tests-748%20passed-brightgreen)](smoke_report.txt)
[![Production](https://img.shields.io/badge/production-%E5%B7%B2%E6%99%8B%E5%8D%87-blue)](CURRENT_ROUTE.json)

```
production_promotion_approved: true          # 生产晋升已完成
broader_real_chain_testing_unblocked: true   # 广域真实链路已解锁
hardcoded_driver_replacement_approved: true  # 硬编码驱动替换已授权
Smoke: 5/5 PASS | 748 测试通过 (532 核心 + 216 端到端)
```

## 子项目

| 项目 | 路径 | 说明 |
|------|------|------|
| **codegraph** | `codegraph/` | 本地优先的代码智能库（tree-sitter），提供 CLI 和 MCP 服务端，为 AI Agent 暴露知识图谱 |
| **ai-workflow-hub** | `ai-workflow-hub/` | OpenCode 驱动的编码自动化 — 4 节点流水线（human_gate / executor / tester / fixer），支持 SADP TaskSpec |
| **ai-workflow-hub-e2e** | `ai-workflow-hub-e2e/` | 端到端证据完整性与门禁测试 — API 集成、完整性看门狗、模型验证、SHA256 签名 |

## 架构

```
codegraph (MCP 就绪) → ai-workflow-hub (核心状态机) → ai-workflow-hub-e2e (证据完整性)
```

## 快速开始

```bash
# 一键验证所有项目
python smoke_test.py

# 单独检查
cd codegraph && npx tsc --noEmit           # TypeScript 类型检查
cd ai-workflow-hub && pytest tests/ -v     # 532 核心测试
cd ai-workflow-hub-e2e && pytest tests/ -v # 216 端到端测试
```

## 治理模型

- **证据优先**：所有声明必须有 ZIP 证据包中的可验证证据
- **Fail-Closed**：review_unverified / RID 不匹配 / CDP 不可用 → 立即停止
- **GPT 为最终审查权威**：所有授权必须通过 GPT 审查的证据包
- **证据只追加**：历史证据不可删除、移动、重命名
- **分阶段解锁**：blocked items 通过 P0-P15 顺序流水线逐步解锁

## Guard 系统

10/10 提交脚本通过 `tools/submission_guard.py` 受保护：

| 函数 | 用途 |
|------|------|
| `pre_submit_gate()` | 提交前去重检查（30s 冷却，最多 3 次重试） |
| `record_submission_result()` | 提交后追加日志记录，fail-closed |
| `check_before_submit()` | 飞行前提交校验 |
| `record_submission()` | 底层日志写入 |
| `get_submission_summary()` | 诊断聚合查询 |

## 环境要求

- Python >= 3.10
- Node.js >= 20.0.0
- `codegraph/node_modules/` 已安装（`npm ci`）
- `ai-workflow-hub` 依赖已安装（`pip install -e ".[dev]"`）
- `ai-workflow-hub-e2e` 依赖已安装（`pip install -e .`）

## 许可证

MIT
