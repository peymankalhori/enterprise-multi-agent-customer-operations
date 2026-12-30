from pathlib import Path


def chunk_markdown(
    content: str,
    source: str,
    max_chars: int = 1000,
    overlap: int = 150,
) -> list[dict]:
    chunks = []
    current_section = "General"
    buffer = []

    def save_buffer():
        nonlocal buffer

        text = "\n".join(buffer).strip()
        if not text:
            return

        start = 0

        while start < len(text):
            end = min(start + max_chars, len(text))
            chunk_text = text[start:end].strip()

            if chunk_text:
                chunks.append(
                    {
                        "text": chunk_text,
                        "source": source,
                        "section": current_section,
                    }
                )

            if end == len(text):
                break

            start = end - overlap

        buffer = []

    for line in content.splitlines():
        if line.startswith("#"):
            save_buffer()
            current_section = line.lstrip("#").strip()
        else:
            buffer.append(line)

    save_buffer()

    return chunks


def load_markdown_file(path: Path) -> list[dict]:
    content = path.read_text(encoding="utf-8")

    return chunk_markdown(
        content=content,
        source=path.name,
    )