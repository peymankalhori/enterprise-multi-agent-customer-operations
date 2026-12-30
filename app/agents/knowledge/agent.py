
from typing import Any

from app.providers.cloudflare import CloudflareProvider
from app.rag.embeddings import CloudflareEmbeddings
from app.rag.store import KnowledgeStore


SYSTEM_PROMPT = """
You are the Knowledge and Policy Agent.

Answer the user's question using ONLY the retrieved policy evidence.

Rules:
1. Never invent policies or business rules.
2. Never use general knowledge as organizational policy.
3. If evidence is insufficient, clearly say so.
4. Distinguish requesting a refund from approving or executing it.
5. Never claim that a refund or financial action was executed.
6. Cite policy claims using:
   [Source: policy_id | section]
7. Respond in Persian when the user writes in Persian.
8. Documents marked synthetic are experimental examples,
   not real organizational policies.
9. Do not output internal reasoning.
10. Keep the answer concise and directly relevant.
"""


class KnowledgeAgent:
    def __init__(
        self,
        provider: CloudflareProvider | None = None,
        embeddings: CloudflareEmbeddings | None = None,
        store: KnowledgeStore | None = None,
        top_k: int = 3,
    ) -> None:
        self.provider = provider or CloudflareProvider()
        self.embeddings = embeddings or CloudflareEmbeddings()
        self.store = store or KnowledgeStore()
        self.top_k = top_k

    async def run(
        self,
        user_message: str,
    ) -> dict[str, Any]:

        query_vectors = await self.embeddings.embed(
            [user_message]
        )

        if not query_vectors or not query_vectors[0]:
            return {
                "status": "embedding_failed",
                "response": "",
                "sources": [],
                "retrieved_chunks": 0,
            }

        retrieved = self.store.search(
            query_embedding=query_vectors[0],
            top_k=self.top_k,
        )

        if not retrieved:
            return {
                "status": "no_evidence",
                "response": (
                    "اطلاعات سیاستی مرتبط در اسناد موجود پیدا نشد؛ "
                    "بنابراین امکان تعیین پاسخ بر اساس سیاست‌های "
                    "سازمان وجود ندارد."
                ),
                "sources": [],
                "retrieved_chunks": 0,
            }

        evidence_parts = []
        sources = []

        for item in retrieved:
            metadata = item["metadata"]

            source = {
                "policy_id": metadata["policy_id"],
                "file": metadata["source"],
                "section": metadata["section"],
                "synthetic": metadata["synthetic"],
                "distance": item["distance"],
            }

            if source not in sources:
                sources.append(source)

            # Keep each retrieved chunk bounded.
            chunk_text = item["text"][:1800]

            evidence_parts.append(
                f"""
[SOURCE: {metadata['policy_id']} | {metadata['section']}]
[SYNTHETIC: {metadata['synthetic']}]

{chunk_text}
"""
            )

        evidence = "\n\n".join(evidence_parts)

        messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": f"""
سؤال مشتری:
{user_message[:1500]}

شواهد بازیابی‌شده از پایگاه دانش:
{evidence}

دستور:
- فقط بر اساس شواهد بالا پاسخ بده.
- هر ادعای سیاستی را با منبع آن ارجاع بده.
- اگر شواهد کافی نیست، صریحاً اعلام کن.
- پاسخ فارسی و مختصر باشد.
- هیچ اقدام مالی را انجام‌شده تلقی نکن.
""",
            },
        ]

        response = await self.provider.chat(
            messages=messages,
            max_tokens=1400,
        )

        choices = response.get("choices") or []
        if not choices:
            return {
                "status": "generation_failed",
                "response": "",
                "sources": sources,
                "retrieved_chunks": len(retrieved),
                "error": "Cloudflare returned no choices.",
            }

        choice = choices[0]
        message = choice.get("message") or {}
        answer = (message.get("content") or "").strip()

        if not answer:
            return {
                "status": "generation_failed",
                "response": "",
                "sources": sources,
                "retrieved_chunks": len(retrieved),
                "finish_reason": choice.get("finish_reason"),
                "error": "Model returned empty user-facing content.",
            }

        return {
            "status": "completed",
            "response": answer,
            "sources": sources,
            "retrieved_chunks": len(retrieved),
            "finish_reason": choice.get("finish_reason"),
        }
