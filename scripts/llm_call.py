#!/usr/bin/env python3
"""通用 LLM 调用器：同时适配 OpenAI(Codex) 与 DeepSeek，支持无密钥 mock 模式。

用法示例：
  python scripts/llm_call.py --provider openai --system-file prompts/codex-planner.md \
      --user-file /tmp/issue.md > /tmp/plan.json
  python scripts/llm_call.py --provider deepseek --system-file prompts/deepseek-reviewer.md \
      --user "$REVIEW_INPUT" > /tmp/verdict.json
  python scripts/llm_call.py --mock --mock-file tests/mock_verdict_fail.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

DEFAULT_BASE = {
    "openai": "https://api.openai.com/v1",
    "deepseek": "https://api.deepseek.com",
}
DEFAULT_KEY_ENV = {
    "openai": "OPENAI_API_KEY",
    "deepseek": "DEEPSEEK_API_KEY",
}


def read_text(path: str | None) -> str:
    if not path:
        return ""
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read().strip()


def strip_fence(text: str) -> str:
    """模型偶尔会包 ```json ... ```，剥掉外壳。"""
    t = text.strip()
    if t.startswith("```"):
        lines = t.splitlines()
        lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        t = "\n".join(lines).strip()
    return t


def resolve_model(provider: str, explicit: str | None) -> str:
    # 模型名一律走环境变量，禁止硬编码（Codex 多个旧别名已停用）。
    if explicit:
        return explicit
    if provider == "openai":
        return os.environ.get("CODEX_MODEL", os.environ.get("LLM_MODEL", "gpt-4.1"))
    return os.environ.get("DEEPSEEK_MODEL", os.environ.get("LLM_MODEL", "deepseek-chat"))


def call_llm(base_url: str, api_key: str, model: str, system: str, user: str) -> str:
    endpoint = base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": 0,
        "stream": False,
    }
    req = urllib.request.Request(
        endpoint,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code} from {endpoint}: {detail[:500]}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"无法连接 {endpoint}: {exc.reason}") from exc

    try:
        return body["choices"][0]["message"]["content"] or ""
    except (KeyError, IndexError) as exc:
        raise RuntimeError(f"响应结构异常: {str(body)[:500]}") from exc


def main() -> int:
    ap = argparse.ArgumentParser(description="OpenAI/DeepSeek 通用调用器")
    ap.add_argument("--provider", choices=["openai", "deepseek"], default="openai")
    ap.add_argument("--base-url", help="覆盖默认端点")
    ap.add_argument("--api-key-env", help="覆盖默认密钥环境变量名")
    ap.add_argument("--model", help="覆盖模型名（默认读环境变量）")
    ap.add_argument("--system-file", help="system prompt 文件路径")
    ap.add_argument("--user", help="用户内容字符串")
    ap.add_argument("--user-file", help="用户内容文件路径")
    ap.add_argument("--mock", action="store_true", help="不调用 API，用于本地验证流程")
    ap.add_argument("--mock-file", help="mock 模式下的响应文件")
    args = ap.parse_args()

    if args.mock:
        if args.mock_file:
            out = read_text(args.mock_file)
        else:
            out = json.dumps({"mock": True, "provider": args.provider}, ensure_ascii=False)
        print(strip_fence(out))
        return 0

    key_env = args.api_key_env or DEFAULT_KEY_ENV[args.provider]
    api_key = os.environ.get(key_env, "")
    if not api_key:
        print(f"缺少密钥：环境变量 {key_env} 未设置", file=sys.stderr)
        return 2

    base_url = args.base_url or os.environ.get("LLM_BASE_URL") or DEFAULT_BASE[args.provider]
    model = resolve_model(args.provider, args.model)
    system = read_text(args.system_file)
    user = args.user or read_text(args.user_file)
    if not sys.stdin.isatty():
        user = user or sys.stdin.read().strip()
    if not user:
        print("用户内容为空：请用 --user / --user-file 或 stdin 提供", file=sys.stderr)
        return 2

    try:
        result = call_llm(base_url, api_key, model, system, user)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 3

    print(strip_fence(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
