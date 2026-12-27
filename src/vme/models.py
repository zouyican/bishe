from __future__ import annotations

import base64
import json
import os
import re
from pathlib import Path

import requests


def load_env(path: Path):
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition("=")
        if sep and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key.strip()):
            # Existing process environment takes precedence; no shell expansion/evaluation.
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def parse_answer(text: str, n: int) -> tuple[int | None, str]:
    text = text.strip()
    if text.startswith("```") and text.endswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.I)
        text = re.sub(r"\s*```$", "", text)
    try:
        obj = json.loads(text)
        value = obj.get("answer") if isinstance(obj, dict) else None
        mode = "json"
    except json.JSONDecodeError:
        value, mode = text, "bare_letter"
    if not isinstance(value, str) or not re.fullmatch("[A-Za-z]", value.strip()):
        return None, "invalid_format"
    index = ord(value.strip().upper())-ord("A")
    if index >= n:
        return None, "out_of_range"
    return index, mode


class ModelError(Exception):
    """Message deliberately excludes request headers, credentials and response bodies."""


class MockModel:
    def __init__(self, cfg: dict):
        self.cfg = cfg

    def predict(self, *, system: str, prompt: str, image: Path | None, choices: list[str]):
        mode = self.cfg.get("mock_mode", "position_a")
        index = min(range(len(choices)), key=lambda i: choices[i]) if mode == "content_fixed" else 0
        return {"text": json.dumps({"answer": chr(65+index)}), "usage": {},
                "resolved_model": "MOCK-NOT-A-REAL-MODEL", "finish_reason": "mock",
                "response_id": None}


class OpenAICompatible:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.key = os.environ.get(cfg["api_key_env"], "").strip()
        if not self.key:
            raise ValueError(f"Missing API key environment variable: {cfg['api_key_env']}")
        self.session = requests.Session()
        # No automatic retries: a timed-out request can still have been billed.
        self.session.mount("https://", requests.adapters.HTTPAdapter(max_retries=0))

    def predict(self, *, system: str, prompt: str, image: Path | None, choices: list[str]):
        cfg = self.cfg
        content = []
        if image is not None:
            encoded = base64.b64encode(image.read_bytes()).decode("ascii")
            content.append({"type": "image_url", "image_url": {"url": "data:image/png;base64,"+encoded}})
        content.append({"type": "text", "text": prompt})
        payload = {"model": cfg["model"], "temperature": cfg.get("temperature", 0),
            "max_tokens": cfg.get("max_tokens", 128),
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": content}],
            **cfg.get("extra_body", {})}
        try:
            r = self.session.post(cfg["base_url"].rstrip("/")+"/chat/completions",
                headers={"Authorization": "Bearer "+self.key, "Content-Type": "application/json"},
                json=payload, timeout=(15, cfg.get("timeout_seconds", 90)), allow_redirects=False)
        except requests.exceptions.SSLError:
            raise ModelError("TLS certificate validation failed; configure REQUESTS_CA_BUNDLE if needed") from None
        except requests.exceptions.Timeout:
            raise ModelError("API timeout; billing may have occurred; no automatic retry") from None
        except requests.exceptions.RequestException:
            raise ModelError("API connection failed; no automatic retry") from None
        if r.status_code != 200:
            raise ModelError(f"API HTTP {r.status_code}; check provider console; response body omitted")
        try:
            obj = r.json()
            choice = obj["choices"][0]
            text = choice["message"]["content"]
            if not isinstance(text, str):
                raise TypeError
            usage = obj.get("usage", {})
            return {"text": text.replace(self.key, "[REDACTED]"),
                    "usage": usage if isinstance(usage, dict) else {},
                    "resolved_model": obj.get("model", cfg["model"]),
                    "finish_reason": choice.get("finish_reason"), "response_id": obj.get("id")}
        except (ValueError, KeyError, IndexError, TypeError):
            raise ModelError("API returned an unsupported response structure") from None


def get_model(cfg: dict):
    return MockModel(cfg) if cfg["provider"] == "mock" else OpenAICompatible(cfg)

