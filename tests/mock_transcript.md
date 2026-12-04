# 三方协作闭环 · 本地仿真记录

> 模式：mock（不调用真实 API）｜ 生成时间：见运行日志 ｜ 用途：验证协议与状态机

---

## 步骤 1 · Codex 拆解需求并定义验收标准

`role=codex` · `type=PLAN`

```json
<!-- AI-MSG v1 | role=codex | type=PLAN -->
{
  "issue": 1,
  "summary": "实现一个对空输入安全的 foo() 函数并补齐单元测试",
  "tasks": [
    {
      "id": "T1",
      "title": "实现 foo() 空输入保护",
      "scope": "src/foo.py",
      "priority": "P0"
    },
    {
      "id": "T2",
      "title": "补充单元测试",
      "scope": "tests/test_foo.py",
      "priority": "P1"
    }
  ],
  "acceptance_criteria": [
    "AC-1: foo(None) 返回 0，不抛异常",
    "AC-2: tests/test_foo.py 至少覆盖空输入与正常输入两个用例",
    "AC-3: 不引入新的第三方依赖"
  ],
  "blocking_questions": []
}
```

## 步骤 2 · Codex 派单给 WorkBuddy

`role=codex` · `type=ASSIGN`

```json
<!-- AI-MSG v1 | role=codex | type=ASSIGN -->
{
  "task_id": "T1",
  "assignee": "workbuddy",
  "scope": [
    "src/foo.py",
    "tests/test_foo.py"
  ],
  "deadline": "本轮 PR",
  "issue": 1
}
```

## 步骤 3 · WorkBuddy 首次交付（缺单测）

`role=workbuddy` · `type=DELIVER`

```json
<!-- AI-MSG v1 | role=workbuddy | type=DELIVER -->
{
  "pr": 2,
  "Issue": 1,
  "branch": "feat/foo-guard",
  "changed": [
    "src/foo.py"
  ],
  "self_check": "foo(None) == 0 已手工验证"
}
```

## 步骤 4 · DeepSeek 验收：FAIL

`role=deepseek` · `type=VERDICT`

```json
<!-- AI-MSG v1 | role=deepseek | type=VERDICT -->
{
  "verdict": "FAIL",
  "pr": 2,
  "checks": [
    {
      "id": "AC-1",
      "result": "PASS",
      "evidence": "src/foo.py:7 对 None 返回 0"
    },
    {
      "id": "AC-2",
      "result": "FAIL",
      "evidence": "tests/test_foo.py 仅含 1 个用例，缺空输入用例"
    },
    {
      "id": "AC-3",
      "result": "PASS",
      "evidence": "diff 中无 import 新增"
    }
  ],
  "summary": "AC-2 未通过，缺空输入单元测试",
  "blocking_issues": [
    "在 tests/test_foo.py 增加 test_foo_none()，断言 foo(None) == 0"
  ]
}
```

## 步骤 5 · Codex 终审：打回返工

`role=codex` · `type=GATE`

```json
<!-- AI-MSG v1 | role=codex | type=GATE -->
{
  "action": "REWORK",
  "pr": 2,
  "reason": "DeepSeek verdict=FAIL，AC-2 无通过证据，返工轮次 0 未超上限",
  "instructions": [
    "在 tests/test_foo.py 增加 test_foo_none()，断言 foo(None) == 0",
    "重新推送 commit 并更新 PR，等待 DeepSeek 复验"
  ]
}
```

## 步骤 6 · WorkBuddy 返工并推送新 commit

`role=workbuddy` · `type=DELIVER`

```json
<!-- AI-MSG v1 | role=workbuddy | type=DELIVER -->
{
  "pr": 2,
  "Issue": 1,
  "branch": "feat/foo-guard",
  "changed": [
    "src/foo.py",
    "tests/test_foo.py"
  ],
  "self_check": "按 GATE 意见补齐 test_foo_none()"
}
```

## 步骤 7 · DeepSeek 复验：PASS

`role=deepseek` · `type=VERDICT`

```json
<!-- AI-MSG v1 | role=deepseek | type=VERDICT -->
{
  "verdict": "PASS",
  "pr": 2,
  "checks": [
    {
      "id": "AC-1",
      "result": "PASS",
      "evidence": "src/foo.py:7 对 None 返回 0"
    },
    {
      "id": "AC-2",
      "result": "PASS",
      "evidence": "tests/test_foo.py:3 与 :8 两个用例"
    },
    {
      "id": "AC-3",
      "result": "PASS",
      "evidence": "diff 中无 import 新增"
    }
  ],
  "summary": "全部 AC 通过，建议合并",
  "blocking_issues": []
}
```

## 步骤 8 · Codex 终审：MERGE

`role=codex` · `type=GATE`

```json
<!-- AI-MSG v1 | role=codex | type=GATE -->
{
  "action": "MERGE",
  "pr": 2,
  "reason": "DeepSeek verdict=PASS，三条 AC 均有证据，返工 1 轮未超上限",
  "instructions": []
}
```

---

## 结论

| 校验项 | 结果 |
|---|---|
| FAIL 结论是否被放行 | 否，已触发 REWORK |
| PASS 结论是否允许合并 | 是，触发 MERGE |
| 每条 AC 是否有证据 | 是 |
| AC 数量与验收项是否一致 | 是（3 条） |
| 协议头 role/type 是否完整 | 是 |

**闭环验证通过。** 真实运行需配置 API 密钥，见 README.md。
