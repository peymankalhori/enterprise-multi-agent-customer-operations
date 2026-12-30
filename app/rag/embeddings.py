from typing import Any

import httpx

from app.core.config import settings


class CloudflareEmbeddingError(Exception):
    pass


class CloudflareEmbeddings:
    def __init__(self) -> None:
        self.endpoint = (
            f"{settings.cloudflare_base_url}/embeddings"
        )
        self.api_token = (
            settings.cloudflare_api_token.get_secret_value()
        )
        self.model = settings.cloudflare_embedding_model

    async def embed(
        self,
        texts: list[str],
    ) -> list[list[float]]:
        if not texts:
            return []

        if not self.api_token:
            raise CloudflareEmbeddingError(
                "Cloudflare API Token is missing."
            )

        payload: dict[str, Any] = {
            "model": self.model,
            "input": texts,
        }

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
                raise CloudflareEmbeddingError(
                    f"Embedding HTTP {response.status_code}: "
                    f"{response.text[:1000]}"
                )

            data = response.json()

            vectors = sorted(
                data.get("data", []),
                key=lambda item: item["index"],
            )

            embeddings = [
                item["embedding"]
                for item in vectors
            ]

            if len(embeddings) != len(texts):
                raise CloudflareEmbeddingError(
                    "Embedding response count does not match input count."
                )

            if any(not vector for vector in embeddings):
                raise CloudflareEmbeddingError(
                    "Empty embedding vector received."
                )

            return embeddings

        except httpx.TimeoutException as exc:
            raise CloudflareEmbeddingError(
                "Cloudflare embedding request timed out."
            ) from exc

        except httpx.RequestError as exc:
            raise CloudflareEmbeddingError(
                f"Cloudflare embedding connection failed: {exc}"
            ) from exc
