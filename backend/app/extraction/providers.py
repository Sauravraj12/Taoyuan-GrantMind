import json

import httpx

from app.core.config import get_settings


def configured_extraction_model_name() -> str:
    settings = get_settings()
    provider = settings.llm_provider.lower()
    if provider == "openai" and settings.openai_api_key:
        return f"openai/{settings.openai_model}"
    if provider == "gemini" and settings.gemini_api_key:
        return f"gemini/{settings.gemini_model}"
    if provider == "claude" and settings.anthropic_api_key:
        return f"claude/{settings.anthropic_model}"
    return "source-label-parser"


def extract_with_configured_llm(text: str) -> dict | None:
    settings = get_settings()
    provider = settings.llm_provider.lower()
    prompt = (
        "Extract the 15 eligibility fields from this government document. "
        "Return JSON only. Use null when unavailable. Do not infer missing values. "
        "For each field include value and evidence. Document:\n" + text[:12000]
    )

    if provider == "openai" and settings.openai_api_key:
        response = httpx.post(
            f"{settings.openai_api_base.rstrip('/')}/chat/completions",
            headers={"Authorization": f"Bearer {settings.openai_api_key}"},
            json={
                "model": settings.openai_model,
                "response_format": {"type": "json_object"},
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=60,
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        return json.loads(content)

    if provider == "gemini" and settings.gemini_api_key:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_model}:generateContent"
        response = httpx.post(
            url,
            params={"key": settings.gemini_api_key},
            json={"contents": [{"parts": [{"text": prompt}]}]},
            timeout=60,
        )
        response.raise_for_status()
        content = response.json()["candidates"][0]["content"]["parts"][0]["text"]
        return json.loads(content)

    if provider == "claude" and settings.anthropic_api_key:
        response = httpx.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": settings.anthropic_api_key,
                "anthropic-version": "2023-06-01",
            },
            json={
                "model": settings.anthropic_model,
                "max_tokens": 4000,
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=60,
        )
        response.raise_for_status()
        content = response.json()["content"][0]["text"]
        return json.loads(content)

    return None
