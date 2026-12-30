import asyncio
from pathlib import Path

from app.rag.chunker import load_markdown_file
from app.rag.embeddings import CloudflareEmbeddings
from app.rag.store import KnowledgeStore


BASE_DIR = Path(__file__).resolve().parents[1]
POLICY_DIR = BASE_DIR / "knowledge_base" / "policies"


async def main():
    print("\n=== KNOWLEDGE INGESTION ===")

    embedding_service = CloudflareEmbeddings()
    store = KnowledgeStore(
        path=str(BASE_DIR / "storage" / "chroma")
    )

    files = sorted(POLICY_DIR.glob("*.md"))

    if not files:
        raise RuntimeError("No policy documents found.")

    all_chunks = []

    for path in files:
        policy_id = path.stem

        chunks = load_markdown_file(path)

        for index, chunk in enumerate(chunks):
            chunk.update(
                {
                    "id": f"{policy_id}:{index}",
                    "policy_id": policy_id,
                    "synthetic": True,
                }
            )

        all_chunks.extend(chunks)

    print("DOCUMENTS:", len(files))
    print("CHUNKS:", len(all_chunks))

    texts = [
        chunk["text"]
        for chunk in all_chunks
    ]

    embeddings = await embedding_service.embed(texts)

    inserted = store.upsert_chunks(
        chunks=all_chunks,
        embeddings=embeddings,
    )

    print("EMBEDDINGS:", len(embeddings))
    print("UPSERTED:", inserted)
    print("COLLECTION COUNT:", store.collection.count())

    assert inserted == len(all_chunks)

    print("\nKNOWLEDGE_INGESTION_PASSED")


if __name__ == "__main__":
    asyncio.run(main())