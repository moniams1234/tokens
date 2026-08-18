from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PRICES_USD_PER_MILLION = {
    "gpt-5-mini": {"input": 0.25, "cached_input": 0.025, "output": 2.00},
    "gpt-5-nano": {"input": 0.05, "cached_input": 0.005, "output": 0.40},
    "gpt-5.4-mini": {"input": 0.75, "cached_input": 0.075, "output": 4.50},
    "gpt-5.4-nano": {"input": 0.20, "cached_input": 0.02, "output": 1.25},
    "gpt-5.6-luna": {"input": 0.20, "cached_input": 0.10, "output": 1.20},
    "gpt-5.6-terra": {"input": 2.00, "cached_input": 0.25, "output": 12.00},
    "gpt-5.6-sol": {"input": 5.00, "cached_input": 0.50, "output": 30.00},
}


def resolve_price(model: str) -> tuple[str | None, dict[str, float] | None]:
    if model in PRICES_USD_PER_MILLION:
        return model, PRICES_USD_PER_MILLION[model]
    for name in sorted(PRICES_USD_PER_MILLION, key=len, reverse=True):
        if model.startswith(name + "-"):
            return name, PRICES_USD_PER_MILLION[name]
    return None, None


def usage_record(
    response: dict[str, Any], agent: str, document: str, activity: str = "analiza dokumentu"
) -> dict[str, Any]:
    usage = response.get("usage") or {}
    input_details = usage.get("input_tokens_details") or {}
    output_details = usage.get("output_tokens_details") or {}
    input_tokens = int(usage.get("input_tokens") or 0)
    cached_tokens = int(input_details.get("cached_tokens") or 0)
    output_tokens = int(usage.get("output_tokens") or 0)
    reasoning_tokens = int(output_details.get("reasoning_tokens") or 0)
    model = str(response.get("model") or "unknown")
    price_name, prices = resolve_price(model)
    cost = None
    if prices:
        uncached = max(input_tokens - cached_tokens, 0)
        cost = (
            uncached * prices["input"]
            + cached_tokens * prices["cached_input"]
            + output_tokens * prices["output"]
        ) / 1_000_000
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "agent": agent,
        "activity": activity,
        "document": document,
        "model": model,
        "price_table": price_name,
        "response_id": response.get("id"),
        "input_tokens": input_tokens,
        "cached_input_tokens": cached_tokens,
        "output_tokens": output_tokens,
        "reasoning_tokens": reasoning_tokens,
        "total_tokens": int(usage.get("total_tokens") or input_tokens + output_tokens),
        "cost_usd": cost,
    }


def record_response(
    response: dict[str, Any],
    agent: str,
    document: str,
    log_path: Path,
    activity: str = "analiza dokumentu",
) -> dict[str, Any]:
    record = usage_record(response, agent, document, activity)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record
