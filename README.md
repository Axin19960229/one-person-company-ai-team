# 一人公司 · 三方 AI 员工项目组

**结论：协作协议、三个自动化流程、调用脚本已交付，本地 mock 闭环验证通过。真实运行需补 2 个 API 密钥 + 3 个变量。**

---

## 一、当前状态

| 项目 | 状态 | 说明 |
|---|---|---|
| 协作协议 / 状态机 | 已完成 | `PROTOCOL.md` |
| Codex 拆解派单流程 | 已完成 | `.github/workflows/01-codex-plan.yml` |
| DeepSeek 验收流程 | 已完成 | `.github/workflows/02-deepseek-review.yml` |
| Codex 终审决策流程 | 已完成 | `.github/workflows/03-codex-gate.yml` |
| 通用调用脚本 | 已完成 | `scripts/llm_call.py`，支持 mock |
| 本地闭环仿真 | 已通过 | `python scripts/simulate.py` |
| 真实 API 连通 | **未验证** | 本机无 OpenAI / DeepSeek 密钥 |
| Codex CLI / gh CLI | **未安装** | 本机 PATH 中不存在，GitHub 操作走已连接的 MCP |

---

## 二、三方如何链接

| 角色 | 接入方式 | 触发条件 |
|---|---|---|
| Codex | OpenAI Chat Completions API | 新 Issue 打 `status:new` 标签；PR 收到 VERDICT 评论 |
| DeepSeek | `https://api.deepseek.com/chat/completions` | PR 打开 / 更新 commit |
| WorkBuddy | 本地 IDE Agent（即当前助手） | 老板在本地说"处理 Issue #N"，由 WorkBuddy 读 Issue、开发、提 PR |

**重要边界**：WorkBuddy 是本地 Agent，没有公开的云端触发 API，因此这一环是**人工在本地发起**，不是 GitHub Actions 自动触发。若要全自动，需另配一台常驻机器做轮询。

---

## 三、部署步骤

1. 新建**私有**仓库（当前账号 `Axin19960229`），把本目录 push 上去。
2. Settings → Secrets → Actions，新增：
   - `OPENAI_API_KEY`
   - `DEEPSEEK_API_KEY`
3. Settings → Variables → Actions，新增：
   - `CODEX_MODEL`（例：当前可用的 GPT 系列编码模型，需自行在 OpenAI 模型页确认）
   - `DEEPSEEK_MODEL`（例：`deepseek-chat`）
   - `OPENAI_BASE_URL`（默认 `https://api.openai.com/v1`，可不填）
   - `DEEPSEEK_BASE_URL`（默认 `https://api.deepseek.com`，可不填）
4. 建标签：`status:new`、`status:planned`、`status:in-progress`、`status:review`、`status:passed`、`status:rejected`、`status:merged`、`status:escalated`。
5. 建一个测试 Issue，内容写清需求，打 `status:new`。
6. WorkBuddy 收到派单后开发并提 PR，**PR 正文必须写 `Refs #<工单号>`**。

---

## 四、一次完整闭环

```
老板建 Issue + status:new
   ↓  Actions 01
Codex 写 PLAN/ASSIGN → status:planned
   ↓  本地对 WorkBuddy 下指令
WorkBuddy 开发 → PR → status:review
   ↓  Actions 02
DeepSeek 写 VERDICT → status:passed 或 status:rejected
   ↓  Actions 03
Codex 写 GATE → MERGE / REWORK / ESCALATE
   ↓  REWORK 时回到 WorkBuddy
```

返工上限 3 轮，第 4 次 FAIL 转 `status:escalated` 交老板裁决。

---

## 五、本地验证

```bash
python scripts/simulate.py
# 产出 tests/mock_transcript.md，含 FAIL→返工→PASS→合并完整消息链
```

mock 模式不调用任何 API，不花钱，用于验证协议自洽。

---

## 六、已知限制与风险

- **自动合并风险**：`03-codex-gate.yml` 会在 PASS 后直接 squash merge。建议先在测试仓库启用 branch protection，或把 `gh pr merge --squash` 改为 `--auto`。
- **模型名易过期**：`codex-mini-latest`、`gpt-5.1-codex-mini` 官方页已标注停用，脚本不硬编码，但变量值仍需你确认。
- **DeepSeek 只读不执行**：验收基于静态 diff，无法替代真实 CI。建议在仓库另配常规测试 workflow。
- **凭据安全**：密钥只放 Secrets；不要把 API key 写进 Issue、PR 或代码。
- **责任边界**：涉及付款、生产数据、对外发送的动作，协议规定一律升级给老板。

---

## 七、依据来源

- DeepSeek API Docs：<https://api-docs.deepseek.com/zh-cn/api/create-chat-completion>（2026-12-03 查询）
- OpenAI Platform 模型页：<https://platform.openai.com/docs/models/codex-mini-latest>（标注停用）
- GitHub Actions 事件与权限：GitHub 官方文档

以上均为 2026-12-03 查询结果；模型可用性与定价以官方页面为准。
