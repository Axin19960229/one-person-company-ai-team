# 一人公司 · 三方 AI 员工项目组

**结论：协作协议、三个自动化流程、调用脚本已交付，本地 mock 闭环验证通过。统筹侧底层模型已由 OpenAI 全量替换为 Kimi。真实 API 连通尚未试跑。**

---

## 一、当前状态

| 项目 | 状态 | 说明 |
|---|---|---|
| 协作协议 / 状态机 | 已完成 | `PROTOCOL.md` |
| Codex 拆解派单流程 | 已完成 | `.github/workflows/01-codex-plan.yml`，Kimi 驱动 |
| DeepSeek 验收流程 | 已完成 | `.github/workflows/02-deepseek-review.yml` |
| Codex 终审决策流程 | 已完成 | `.github/workflows/03-codex-gate.yml`，Kimi 驱动 |
| 通用调用脚本 | 已完成 | `scripts/llm_call.py`，provider 为 `kimi` / `deepseek` |
| 本地闭环仿真 | 已通过 | `python scripts/simulate.py` |
| 代码推送 | 已完成 | 公开仓库 `Axin19960229/one-person-company-ai-team` |
| 8 个 `status:` 标签 | 已建成 | 初始化工作流 success |
| 仓库配置 | 已就绪 | 2 个 Secrets + 3 个 Variables（见第三节） |
| 真实 API 连通 | **未验证** | 密钥仅存于 GitHub Secrets，本机无明文，尚未触发试跑 |

> **命名说明**：`Codex` 是「统筹经理」的**职位代号**，不再是 OpenAI 产品名。底层模型为 Kimi，两者不要混淆。

---

## 二、三方如何链接

| 角色 | 接入方式 | 触发条件 |
|---|---|---|
| Codex（统筹） | Kimi `https://api.moonshot.cn/v1/chat/completions` | 新 Issue 打 `status:new` 标签；PR 收到 VERDICT 评论 |
| DeepSeek（验收） | `https://api.deepseek.com/chat/completions` | PR 打开 / 更新 commit |
| WorkBuddy（执行） | 本地 IDE Agent（即当前助手） | 老板在本地说「处理 Issue #N」，由 WorkBuddy 读 Issue、开发、提 PR |

**重要边界**：WorkBuddy 是本地 Agent，没有公开的云端触发 API，因此这一环是**人工在本地发起**，不是 GitHub Actions 自动触发。若要全自动，需另配一台常驻机器做轮询。

---

## 三、仓库配置（当前已配好，无需再改）

### Secrets（密文，只存 GitHub，不可读回明文）

| Name | 用途 |
|---|---|
| `KIMI_API_KEY` | 统筹侧调用 Kimi |
| `DEEPSEEK_API_KEY` | 验收侧调用 DeepSeek |

### Variables（明文）

| Name | 当前值 |
|---|---|
| `KIMI_MODEL` | `kimi-k2.6` |
| `KIMI_BASE_URL` | `https://api.moonshot.cn/v1` |
| `DEEPSEEK_MODEL` | `deepseek-flash` |

`DEEPSEEK_BASE_URL` 可不填，脚本回退到 `https://api.deepseek.com`。

**为什么不用 OpenAI**：官方支持的国家/地区不含中国大陆，平台访问被 Cloudflare 风控拦截；官方明确提示在不支持地区访问可能导致账号被封禁。本方案不绕过该限制。

---

## 四、一次完整闭环

```
老板建 Issue + status:new
   ↓  Actions 01（Kimi 拆解）
Codex 写 PLAN/ASSIGN → status:planned
   ↓  本地对 WorkBuddy 下指令
WorkBuddy 开发 → PR → status:review
   ↓  Actions 02（DeepSeek 验收）
DeepSeek 写 VERDICT → status:passed 或 status:rejected
   ↓  Actions 03（Kimi 终审）
Codex 写 GATE → MERGE / REWORK / ESCALATE
   ↓  REWORK 时回到 WorkBuddy
```

返工上限 3 轮，第 4 次 FAIL 转 `status:escalated` 交老板裁决。

试跑入口：建一个测试 Issue，内容写清需求，打 `status:new`。PR 正文必须写 `Refs #<工单号>`。

---

## 五、本地验证

```bash
python scripts/simulate.py
# 产出 tests/mock_transcript.md，含 FAIL→返工→PASS→合并完整消息链
```

mock 模式不调用任何 API，不花钱，用于验证协议自洽。

---

## 六、已知限制与风险

- **真实调用未验证**：密钥在 GitHub Secrets，本机无明文，未做过端到端 API 调用。首次试跑需监控 401 / 429 / 余额不足。
- **费用风险**：Kimi 按累计充值金额分 Tier，Tier0 并发 1、RPM 3；FAIL 返工会重复调用。建议在 Kimi 控制台设置「项目日消费预算」。
- **Kimi Key 有效期**：v2 Key 创建后不可修改有效期，到期自动失效只能新建，届时需更新 `KIMI_API_KEY`。
- **自动合并风险**：`03-codex-gate.yml` 会在 PASS 后直接 squash merge。建议先在测试仓库启用 branch protection，或把 `gh pr merge --squash` 改为 `--auto`。
- **模型名易过期**：`kimi-k2.6`、`deepseek-flash` 均以平台当前模型列表为准；脚本不硬编码，但变量值需定期核对。
- **DeepSeek 只读不执行**：验收基于静态 diff，无法替代真实 CI。建议在仓库另配常规测试 workflow。
- **凭据安全**：密钥只放 Secrets；不要把 API key 写进 Issue、PR 或代码。
- **责任边界**：涉及付款、生产数据、对外发送的动作，协议规定一律升级给老板。

---

## 七、依据来源

- Kimi 开放平台《快速开始》：<https://platform.kimi.com/docs/api-reference/chat>（模型 ID、base_url）
- Kimi 开放平台《组织管理》：<https://platform.kimi.com/docs/guide/org-best-practice>（v2 Key、有效期、IP 白名单）
- Kimi 开放平台《充值与限速》：<https://platform.kimi.com/docs/pricing/limits>（Tier0 限制）
- DeepSeek API Docs：<https://api-docs.deepseek.com/zh-cn/api/create-chat-completion>
- OpenAI 帮助中心《支持的国家/地区》：区域限制依据
- GitHub Actions 事件与权限：GitHub 官方文档

以上为 2026-12-03 至 12-04 查询与实测结果；模型可用性与定价以官方页面为准。
