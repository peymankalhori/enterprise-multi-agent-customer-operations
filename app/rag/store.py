import chromadb


class KnowledgeStore:
    def __init__(
        self,
        path: str = "./storage/chroma",
        collection_name: str = "customer_policies",
    ) -> None:
        self.client = chromadb.PersistentClient(path=path)

        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def upsert_chunks(
        self,
        chunks: list[dict],
        embeddings: list[list[float]],
    ) -> int:
        if len(chunks) != len(embeddings):
            raise ValueError(
                "Chunks and embeddings must have equal lengths."
            )

        if not chunks:
            return 0

        ids = [
            chunk["id"]
            for chunk in chunks
        ]

        self.collection.upsert(
            ids=ids,
            documents=[
                chunk["text"]
                for chunk in chunks
            ],
            embeddings=embeddings,
            metadatas=[
                {
                    "source": chunk["source"],
                    "section": chunk["section"],
                    "policy_id": chunk["policy_id"],
                    "synthetic": chunk["synthetic"],
                }
                for chunk in chunks
            ],
        )

        return len(chunks)

    def search(
        self,
        query_embedding: list[float],
        top_k: int = 4,
    ) -> list[dict]:
        if self.collection.count() == 0:
            return []

        result = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, self.collection.count()),
            include=[
                "documents",
                "metadatas",
                "distances",
            ],
        )

        documents = result["documents"][0]
        metadatas = result["metadatas"][0]
        distances = result["distances"][0]
        ids = result["ids"][0]

        return [
            {
                "id": ids[index],
                "text": documents[index],
                "metadata": metadatas[index],
                "distance": distances[index],
            }
            for index in range(len(documents))
        ]
