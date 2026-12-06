import json
import logging
from typing import Any, Dict, Optional
import httpx

from app.core.config import get_settings
from app.core.security import sanitize_logs

logger = logging.getLogger(__name__)


class RuntimeAIConfig:
    """In-memory runtime overrides for non-secret settings (API key remains env-only)."""

    def __init__(self):
        settings = get_settings()
        self.ai_provider: str = settings.AI_PROVIDER
        self.ai_model: str = settings.AI_MODEL
        self.ai_base_url: str = settings.AI_BASE_URL
        self.use_template_fallback: bool = True
        self.docker_timeout_seconds: int = settings.DOCKER_TIMEOUT_SECONDS
        self.docker_memory_limit: str = settings.DOCKER_MEMORY_LIMIT
        self.docker_cpu_limit: float = settings.DOCKER_CPU_LIMIT


runtime_config = RuntimeAIConfig()


class AIService:
    """Provider-independent AI service with secure env-based keys and template fallback."""

    def is_ai_configured(self) -> bool:
        settings = get_settings()
        provider = (runtime_config.ai_provider or "template").lower()
        key = (settings.AI_API_KEY or "").strip()
        return provider != "template" and bool(key)

    def get_status(self) -> Dict[str, Any]:
        settings = get_settings()
        configured = self.is_ai_configured()
        return {
            "provider": runtime_config.ai_provider,
            "model": runtime_config.ai_model,
            "base_url": runtime_config.ai_base_url,
            "api_key_configured": bool((settings.AI_API_KEY or "").strip()),
            "api_key_masked": settings.masked_api_key(),
            "use_template_fallback": runtime_config.use_template_fallback,
            "active_mode": "ai" if configured else "template",
        }

    def generate_json(self, system_prompt: str, user_prompt: str) -> Optional[Dict[str, Any]]:
        """Call configured LLM provider to return structured JSON, or None to trigger fallback."""
        if not self.is_ai_configured():
            return None

        settings = get_settings()
        provider = runtime_config.ai_provider.lower()
        api_key = settings.AI_API_KEY.strip()
        model = runtime_config.ai_model

        try:
            if provider in {"openai", "openai_compatible"}:
                base = (runtime_config.ai_base_url or "https://api.openai.com/v1").rstrip("/")
                url = f"{base}/chat/completions"
                headers = {
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                }
                payload = {
                    "model": model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "temperature": 0.2,
                    "response_format": {"type": "json_object"},
                }
                with httpx.Client(timeout=45.0) as client:
                    resp = client.post(url, headers=headers, json=payload)
                    resp.raise_for_status()
                    data = resp.json()
                content = data["choices"][0]["message"]["content"]
                return json.loads(content)

            if provider == "gemini":
                base = (runtime_config.ai_base_url or "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
                url = f"{base}/models/{model}:generateContent"
                headers = {"Content-Type": "application/json", "x-goog-api-key": api_key}
                payload = {
                    "contents": [{"parts": [{"text": f"{system_prompt}\n\n{user_prompt}"}]}],
                    "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
                }
                with httpx.Client(timeout=45.0) as client:
                    resp = client.post(url, headers=headers, json=payload)
                    resp.raise_for_status()
                    data = resp.json()
                content = data["candidates"][0]["content"]["parts"][0]["text"]
                return json.loads(content)

            if provider == "anthropic":
                base = (runtime_config.ai_base_url or "https://api.anthropic.com/v1").rstrip("/")
                url = f"{base}/messages"
                headers = {
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json",
                }
                payload = {
                    "model": model,
                    "max_tokens": 3000,
                    "system": system_prompt,
                    "messages": [{"role": "user", "content": user_prompt}],
                }
                with httpx.Client(timeout=45.0) as client:
                    resp = client.post(url, headers=headers, json=payload)
                    resp.raise_for_status()
                    data = resp.json()
                content = data["content"][0]["text"]
                start = content.find("{")
                end = content.rfind("}")
                if start != -1 and end != -1:
                    return json.loads(content[start : end + 1])

        except Exception as exc:
            logger.warning("AI generation fell back to template engine: %s", sanitize_logs(str(exc)))
            return None

        return None


ai_service = AIService()
