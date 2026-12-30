from typing import Any

import httpx

from app.core.config import settings


class CloudflareProviderError(Exception):
    pass


class CloudflareProvider:
    def __init__(self) -> None:
        self.account_id = settings.cloudflare_account_id
        self.api_token = settings.cloudflare_api_token.get_secret_value()
        self.model = settings.cloudflare_model

        if not self.account_id or not self.api_token:
            raise CloudflareProviderError(
                "Cloudflare Account ID or API Token is missing."
            )

        self.endpoint = (
            f"{settings.cloudflare_base_url}/chat/completions"
        )

    async def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        tool_choice: str = "auto",
        max_tokens: int = 700,
        enable_thinking: bool = False,
    ) -> dict[str, Any]:

        if not 1 <= max_tokens <= 4096:
            raise ValueError(
                "max_tokens must be between 1 and 4096."
            )

        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.1,
            "max_tokens": max_tokens,
            "chat_template_kwargs": {
                "enable_thinking": enable_thinking,
            },
        }

        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = tool_choice

        headers = {
            "Authorization": f"Bearer {self.api_token}",
            "Content-Type": "application/json",
        }

        try:
            async with httpx.AsyncClient(timeout=90.0) as client:
                response = await client.post(
                    self.endpoint,
                    headers=headers,
                    json=payload,
                )

            if response.is_error:
                raise CloudflareProviderError(
                    f"Cloudflare HTTP {response.status_code}: "
                    f"{response.text[:1500]}"
                )

            data = response.json()

            if not data.get("choices"):
                raise CloudflareProviderError(
                    f"Invalid Cloudflare response: {data}"
                )

            return data

        except httpx.TimeoutException as exc:
            raise CloudflareProviderError(
                "Cloudflare request timed out."
            ) from exc

        except httpx.RequestError as exc:
            raise CloudflareProviderError(
                f"Cloudflare connection failed: {exc}"
            ) from exc
