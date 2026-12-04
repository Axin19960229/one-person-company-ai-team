# 一人公司 · 三方 AI 员工协作协议

版本：v1.0 ｜ 生效：2026-12-03 ｜ 办公系统：GitHub 仓库

---

## 一、编制与角色

| 岗位 | 承载方 | 核心职责 | 禁止事项 |
|---|---|---|---|
| 统筹经理 | Codex（Kimi 驱动） | 拆解需求、定验收标准、派单、终审合并 | 不得在无 PASS 结论时合并 |
| 执行员工 | WorkBuddy（本地 IDE） | 认领任务、写代码、提 PR、按驳回意见返工 | 不得改派单范围外文件 |
| 验收员 | DeepSeek | 逐条核验验收标准、出 PASS/FAIL 与证据 | 不得给无证据的模糊评价 |
| 老板 | 人类用户 | 提需求、处理升级争议、配置密钥 | 不参与日常流转 |

**一句话分工**：Codex 定"做什么算做完"，WorkBuddy 做，DeepSeek 判"做没做到"。

---

## 二、办公系统映射

| 现实物件 | GitHub 载体 |
|---|---|
| 工单 | Issue |
| 交付物 | Pull Request |
| 工作群消息 | Issue / PR Comment |
| 任务状态 | Label |
| 自动化员工 | GitHub Actions |
| 公司保险柜 | Repository Secrets |

---

## 三、状态机

```
status:new ──Codex拆解──▶ status:planned ──WorkBuddy认领──▶ status:in-progress
      ──提交PR──▶ status:review ──DeepSeek验收──▶ status:passed
                                             └─▶ status:rejected ──返工──▶ status:in-progress
status:passed ──Codex终审──▶ status:merged
```

规则：

1. 状态只能由对应角色推进，不允许跨角色跳状态。
2. `status:rejected` 必须携带失败验收项编号，否则无效。
3. 返工上限 3 轮；第 4 次 FAIL 自动打 `status:escalated`，交老板裁决。
4. `status:merged` 为终态，不可回退。

---

## 四、消息协议（机器可读）

每条机器人消息首行必须是 HTML 注释头，后续为 JSON 正文。

```
<!-- AI-MSG v1 | role=codex | type=PLAN -->
{ "issue": 1, "tasks": [...], "acceptance_criteria": [...] }
```

| type | 发出方 | 内容要点 |
|---|---|---|
| PLAN | Codex | 子任务拆分、验收标准 AC 列表 |
| ASSIGN | Codex | 指定执行人、范围、截止时间 |
| DELIVER | WorkBuddy | PR 链接、改动摘要、自检结果 |
| VERDICT | DeepSeek | PASS/FAIL、逐条 AC 证据 |
| GATE | Codex | MERGE / REWORK / ESCALATE |
| ESCALATE | Codex | 争议点、双方意见、请求老板裁决 |

---

## 五、验收标准格式

Codex 在 Issue 中必须用以下结构写 AC：

```markdown
## 验收标准（AC）
- AC-1: 函数 foo() 对空输入返回 0，不抛异常
- AC-2: 包含单元测试，覆盖空输入与正常输入
- AC-3: 不引入新第三方依赖
```

DeepSeek 必须逐条返回：

```json
{
  "verdict": "PASS",
  "checks": [
    {"id": "AC-1", "result": "PASS", "evidence": "foo.py:12 返回 0"},
    {"id": "AC-2", "result": "PASS", "evidence": "tests/test_foo.py 含 2 个用例"}
  ],
  "summary": "全部 AC 通过"
}
```

任一条 FAIL 即整体 FAIL。证据必须指向具体文件、行号或命令输出。

---

## 六、闭环时序

| 步骤 | 触发 | 角色 | 产出 |
|---|---|---|---|
| 1 | 老板建 Issue 打 `status:new` | Codex | PLAN + ASSIGN，改 `status:planned` |
| 2 | WorkBuddy 看到派单 | WorkBuddy | 分支开发 → PR，改 `status:review` |
| 3 | PR 打开或更新 | DeepSeek | VERDICT，改 `passed` / `rejected` |
| 4 | VERDICT 评论写入 | Codex | PASS→MERGE；FAIL→REWORK 打回 |
| 5 | 返工 | WorkBuddy | 新 PR commit，回到步骤 3 |

---

## 七、权限与安全边界

- 三个 AI 员工使用同一个仓库的 `GITHUB_TOKEN`，权限按 workflow 最小化下发。
- API 密钥只存 Repository Secrets，禁止写入代码或日志。
- DeepSeek 只读 PR diff 与 Issue 正文，不执行仓库内任意脚本。
- Codex 自动合并仅允许 squash merge，且必须先有 PASS 结论。
- 涉及生产数据、付款、对外发送的动作，一律升级给老板，AI 不得自动执行。

---

## 八、模型名配置（重要）

统筹经理的**职位代号沿用 `Codex`**，但底层模型已由 OpenAI 全量替换为 **Kimi**。原因：OpenAI 官方支持的国家/地区不含中国大陆，平台访问被 Cloudflare 风控拦截；Kimi 提供中国大陆可直连的 OpenAI 兼容端点。因此：

- 模型名不写入代码，统一由 `vars.KIMI_MODEL` / `vars.DEEPSEEK_MODEL` 配置。
- Kimi 端点：`https://api.moonshot.cn/v1/chat/completions`（兼容 OpenAI 格式，实测 POST 无密钥返回 401）。
- DeepSeek 端点：`https://api.deepseek.com/chat/completions`（兼容 OpenAI 格式）。
- 密钥：`secrets.KIMI_API_KEY`（统筹侧）、`secrets.DEEPSEEK_API_KEY`（验收侧）。
- `vars.KIMI_BASE_URL` / `vars.DEEPSEEK_BASE_URL` 留空时，脚本回退到上述默认端点。
- 若再换其他兼容供应商，只改变量与密钥，不改脚本。

来源：Kimi 开放平台《快速开始》《组织管理》《充值与限速》、DeepSeek API Docs、GitHub 仓库配置实测（2026-12-04 查询）。
