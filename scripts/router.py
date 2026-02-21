#!/usr/bin/env python3
"""Cost-aware model router for OpenClaw-style multi-model setups."""

from __future__ import annotations

import argparse
import json
import re
import sys
from typing import Any

# Route aliases should map to real provider/model names in host config.
ROUTE_MAP = {
    "local_fast": {"provider": "ollama", "model": "qwen2.5:14b-instruct"},
    "cloud_mid": {"provider": "anthropic", "model": "claude-3-5-sonnet-latest"},
    "cloud_alt_mid": {"provider": "openrouter", "model": "openai/gpt-4o-mini"},
    "cloud_strong": {"provider": "anthropic", "model": "claude-opus-4-1"},
}

SIMPLE_PATTERNS = [
    r"\b(summar(y|ize)|rewrite|rephrase|translate|extract|classif(y|ication))\b",
    r"(总结|改写|润色|翻译|提取|分类|整理)",
    r"\b(email|note|format|polish)\b",
]

CODE_PATTERNS = [
    r"\b(code|bug|debug|refactor|test|api|endpoint|typescript|python|sql)\b",
    r"(写代码|调试|重构|测试|接口|脚本|报错)",
]

COMPLEX_PATTERNS = [
    r"\b(architecture|tradeoff|multi-step|root cause|incident|production)\b",
    r"\b(strategy|deep analysis|reasoning|design doc)\b",
    r"(架构|权衡|多步骤|根因|生产事故|复杂推理|系统设计)",
]


def has_pattern(text: str, patterns: list[str]) -> bool:
    return any(re.search(pattern, text, re.IGNORECASE) for pattern in patterns)


def fallback_chain(route: str) -> list[str]:
    if route == "local_fast":
        return ["cloud_mid", "cloud_alt_mid"]
    if route == "cloud_mid":
        return ["cloud_alt_mid", "cloud_strong"]
    if route == "cloud_strong":
        return ["cloud_mid", "cloud_alt_mid"]
    return ["cloud_mid", "cloud_alt_mid"]


def route_request(text: str, risk_high: bool = False) -> dict[str, Any]:
    normalized = text.strip()
    if not normalized:
        route = "cloud_mid"
        return {
            "task_type": "unknown",
            "route": route,
            "provider": ROUTE_MAP[route]["provider"],
            "model": ROUTE_MAP[route]["model"],
            "confidence": 0.4,
            "reason": "empty input; use safe default",
            "fallback_chain": fallback_chain(route),
        }

    complex_hit = has_pattern(normalized, COMPLEX_PATTERNS) or risk_high
    code_hit = has_pattern(normalized, CODE_PATTERNS)
    simple_hit = has_pattern(normalized, SIMPLE_PATTERNS)

    if complex_hit:
        route = "cloud_strong"
        task_type = "complex"
        confidence = 0.9
        reason = "complexity/high-risk signal detected"
    elif code_hit:
        route = "cloud_mid"
        task_type = "medium"
        confidence = 0.84
        reason = "code/debug signal detected"
    elif simple_hit:
        route = "local_fast"
        task_type = "simple"
        confidence = 0.86
        reason = "simple text-operation signal detected"
    else:
        route = "local_fast"
        task_type = "simple"
        confidence = 0.65
        reason = "default to local for cost; escalate on quality/timeouts"

    resolved = ROUTE_MAP[route]
    return {
        "task_type": task_type,
        "route": route,
        "provider": resolved["provider"],
        "model": resolved["model"],
        "confidence": confidence,
        "reason": reason,
        "fallback_chain": fallback_chain(route),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Route request to model tier.")
    parser.add_argument(
        "text",
        nargs="?",
        default="",
        help="User request text. If omitted, reads stdin.",
    )
    parser.add_argument(
        "--risk-high",
        action="store_true",
        help="Force conservative escalation for high-impact tasks.",
    )
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="Pretty-print JSON.",
    )
    args = parser.parse_args()

    text = args.text if args.text else sys.stdin.read()
    result = route_request(text=text, risk_high=args.risk_high)
    if args.pretty:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
