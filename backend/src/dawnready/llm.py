"""Amazon Bedrock Converse helper with forced tool-use (structured JSON output).

Tries each model in BEDROCK_MODEL_IDS (comma-separated) in BEDROCK_REGION and
returns the first valid tool input. Callers always have a deterministic fallback.
"""
from __future__ import annotations

import logging
import os
import time

log = logging.getLogger(__name__)
_client = None


def _bedrock():
    global _client
    if _client is None:
        import boto3
        from botocore.config import Config
        _client = boto3.client("bedrock-runtime",
                               region_name=os.environ.get("BEDROCK_REGION", os.environ.get("AWS_REGION", "ap-south-1")),
                               config=Config(read_timeout=15, connect_timeout=5, retries={"max_attempts": 1}))
    return _client


def model_ids() -> list[str]:
    raw = os.environ.get("BEDROCK_MODEL_IDS", "")
    return [m.strip() for m in raw.split(",") if m.strip()]


def enabled() -> bool:
    return os.environ.get("BEDROCK_ENABLED", "true").lower() == "true" and bool(model_ids())


def call_tool(system: str, user: str, tool_name: str, schema: dict, description: str,
              max_tokens: int = 900, temperature: float = 0.2) -> dict:
    """Return {"input": <tool json>, "modelId": str, "latencyMs": int} or raise RuntimeError."""
    if not enabled():
        raise RuntimeError("bedrock disabled")
    errors = []
    for mid in model_ids():
        t0 = time.time()
        try:
            resp = _bedrock().converse(
                modelId=mid,
                system=[{"text": system}],
                messages=[{"role": "user", "content": [{"text": user}]}],
                inferenceConfig={"maxTokens": max_tokens, "temperature": temperature},
                toolConfig={"tools": [{"toolSpec": {"name": tool_name, "description": description,
                                                    "inputSchema": {"json": schema}}}],
                            "toolChoice": {"tool": {"name": tool_name}}},
            )
            for block in resp["output"]["message"]["content"]:
                if "toolUse" in block:
                    return {"input": block["toolUse"]["input"], "modelId": mid,
                            "latencyMs": int((time.time() - t0) * 1000),
                            "usage": resp.get("usage", {})}
            errors.append(f"{mid}: no tool output")
        except Exception as e:  # noqa: BLE001
            errors.append(f"{mid}: {type(e).__name__}: {str(e)[:160]}")
            log.warning("bedrock call failed %s", errors[-1])
    raise RuntimeError(" | ".join(errors))


def call_text(system: str, messages: list[dict], max_tokens: int = 700) -> dict:
    """Plain conversational call (copilot). messages: [{role, text}]."""
    if not enabled():
        raise RuntimeError("bedrock disabled")
    errors = []
    for mid in model_ids():
        t0 = time.time()
        try:
            resp = _bedrock().converse(
                modelId=mid, system=[{"text": system}],
                messages=[{"role": m["role"], "content": [{"text": m["text"]}]} for m in messages],
                inferenceConfig={"maxTokens": max_tokens, "temperature": 0.3})
            text = "".join(b.get("text", "") for b in resp["output"]["message"]["content"])
            return {"text": text, "modelId": mid, "latencyMs": int((time.time() - t0) * 1000)}
        except Exception as e:  # noqa: BLE001
            errors.append(f"{mid}: {type(e).__name__}: {str(e)[:160]}")
    raise RuntimeError(" | ".join(errors))
