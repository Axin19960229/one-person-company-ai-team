#!/usr/bin/env python3
"""本地闭环仿真：不依赖 GitHub 与 API 密钥，验证三方协作协议是否自洽。

运行：python scripts/simulate.py
输出：tests/mock_transcript.md
"""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = pathlib.Path(__file__).resolve().parent.parent
CALLER = ROOT / "scripts" / "llm_call.py"
OUT = ROOT / "tests" / "mock_transcript.md"


def call_mock(provider: str, mock_file: str) -> dict:
    proc = subprocess.run(
        [sys.executable, str(CALLER), "--mock", "--provider", provider,
         "--mock-file", str(ROOT / "tests" / mock_file)],
        capture_output=True, text=True, encoding="utf-8",
    )
    if proc.returncode != 0:
        raise RuntimeError(f"调用失败 {mock_file}: {proc.stderr}")
    return json.loads(proc.stdout)


def main() -> int:
    plan = call_mock("openai", "mock_plan.json")
    verdict_fail = call_mock("deepseek", "mock_verdict_fail.json")
    gate_rework = call_mock("openai", "mock_gate_rework.json")
    verdict_pass = call_mock("deepseek", "mock_verdict_pass.json")
    gate_merge = call_mock("openai", "mock_gate_merge.json")

    # 硬约束校验：任一 FAIL 不得放行；PASS 才允许 MERGE。
    assert verdict_fail["verdict"] == "FAIL"
    assert gate_rework["action"] == "REWORK"
    assert verdict_pass["verdict"] == "PASS"
    assert gate_merge["action"] == "MERGE"
    assert all(c["evidence"] for c in verdict_fail["checks"])
    assert all(c["evidence"] for c in verdict_pass["checks"])
    assert len(plan["acceptance_criteria"]) == len(verdict_fail["checks"])

    lines = [
        "# 三方协作闭环 · 本地仿真记录",
        "",
        "> 模式：mock（不调用真实 API）｜ 生成时间：见运行日志 ｜ 用途：验证协议与状态机",
        "",
        "---",
        "",
    ]

    def emit(role: str, msg_type: str, payload: dict, note: str) -> None:
        lines.extend([
            f"## {note}",
            "",
            f"`role={role}` · `type={msg_type}`",
            "",
            "```json",
            f"<!-- AI-MSG v1 | role={role} | type={msg_type} -->",
            json.dumps(payload, ensure_ascii=False, indent=2),
            "```",
            "",
        ])

    emit("codex", "PLAN", plan, "步骤 1 · Codex 拆解需求并定义验收标准")
    emit("codex", "ASSIGN", {
        "task_id": "T1", "assignee": "workbuddy", "scope": ["src/foo.py", "tests/test_foo.py"],
        "deadline": "本轮 PR", "issue": 1,
    }, "步骤 2 · Codex 派单给 WorkBuddy")
    emit("workbuddy", "DELIVER", {
        "pr": 2, "Issue": 1, "branch": "feat/foo-guard",
        "changed": ["src/foo.py"], "self_check": "foo(None) == 0 已手工验证",
    }, "步骤 3 · WorkBuddy 首次交付（缺单测）")
    emit("deepseek", "VERDICT", verdict_fail, "步骤 4 · DeepSeek 验收：FAIL")
    emit("codex", "GATE", gate_rework, "步骤 5 · Codex 终审：打回返工")
    emit("workbuddy", "DELIVER", {
        "pr": 2, "Issue": 1, "branch": "feat/foo-guard",
        "changed": ["src/foo.py", "tests/test_foo.py"],
        "self_check": "按 GATE 意见补齐 test_foo_none()",
    }, "步骤 6 · WorkBuddy 返工并推送新 commit")
    emit("deepseek", "VERDICT", verdict_pass, "步骤 7 · DeepSeek 复验：PASS")
    emit("codex", "GATE", gate_merge, "步骤 8 · Codex 终审：MERGE")

    lines.extend([
        "---",
        "",
        "## 结论",
        "",
        "| 校验项 | 结果 |",
        "|---|---|",
        "| FAIL 结论是否被放行 | 否，已触发 REWORK |",
        "| PASS 结论是否允许合并 | 是，触发 MERGE |",
        "| 每条 AC 是否有证据 | 是 |",
        "| AC 数量与验收项是否一致 | 是（3 条） |",
        "| 协议头 role/type 是否完整 | 是 |",
        "",
        "**闭环验证通过。** 真实运行需配置 API 密钥，见 README.md。",
        "",
    ])

    OUT.write_text("\n".join(lines), encoding="utf-8")
    print("闭环验证通过：PLAN → ASSIGN → DELIVER → VERDICT(FAIL) → GATE(REWORK)")
    print("               → DELIVER → VERDICT(PASS) → GATE(MERGE)")
    print(f"仿真记录：{OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
