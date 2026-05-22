from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path


TOPIC_KEYWORDS: dict[str, tuple[str, ...]] = {
    "regulation": (
        "epa", "ooooo", "oooob", "ooooc", "subpart", "regulation", "compliance",
        "rule", "directive", "2024/1787", "ogmp", "imeo", "pledge", "intensity",
    ),
    "ldar": (
        "ldar", "leak detection", "ogi", "method 21", "sniffer", "survey", "drone",
        "tdlas", "fixed sensor", "continuous monitor", "satellite", "ghgsat",
        "methanesat", "tropomi", "aerial",
    ),
    "reporting": (
        "co2e", "gwp", "subpart w", "esg", "report", "mrv", "verification",
        "audit", "scope 1", "intensity", "narrative", "csv",
    ),
    "sensor-physics": (
        "ppm", "baseline", "plume", "gaussian", "dispersion", "wind",
        "calibration", "drift", "saturation", "battery", "elevation",
        "absorption", "infrared",
    ),
    "scenario": (
        "scenario", "simulate", "leak event", "blowdown", "rupture",
        "super-emitter", "emission rate", "kg/hr", "wind shift",
    ),
}


@dataclass(frozen=True)
class DocumentChunk:
    id: str
    document_id: str
    title: str
    source_type: str
    source_path: str
    content: str
    section_title: str | None = None
    page_number: int | None = None
    topic: str | None = None
    metadata: dict[str, str] = field(default_factory=dict)


def repo_root() -> Path:
    for parent in Path(__file__).resolve().parents:
        if (parent / "README.md").exists() and (parent / "docs").exists():
            return parent
    return Path(__file__).resolve().parents[3]


def infer_topic(text: str) -> str | None:
    lowered = text.lower()
    scores: dict[str, int] = {}
    for topic, keywords in TOPIC_KEYWORDS.items():
        scores[topic] = sum(lowered.count(keyword) for keyword in keywords)
    best = max(scores, key=lambda key: scores[key])
    return best if scores[best] > 0 else None


def stable_id(*parts: str) -> str:
    digest = hashlib.sha1("::".join(parts).encode("utf-8")).hexdigest()
    return digest[:16]


def split_by_headers(text: str) -> list[tuple[str | None, str]]:
    """Split markdown into (section_title, body) pairs using # and ## headers."""
    lines = text.splitlines()
    sections: list[tuple[str | None, list[str]]] = []
    current_title: str | None = None
    current_body: list[str] = []

    header_pattern = re.compile(r"^(#{1,3})\s+(.+?)\s*$")

    for line in lines:
        match = header_pattern.match(line)
        if match and len(match.group(1)) <= 3:
            if current_body:
                sections.append((current_title, current_body))
            current_title = match.group(2).strip()
            current_body = []
        else:
            current_body.append(line)
    if current_body:
        sections.append((current_title, current_body))

    return [(title, "\n".join(body).strip()) for title, body in sections if "\n".join(body).strip()]


def chunk_section_text(text: str, max_chars: int = 1100, overlap: int = 160) -> list[str]:
    normalized = re.sub(r"\n{3,}", "\n\n", text.strip())
    if not normalized:
        return []
    if len(normalized) <= max_chars:
        return [normalized]

    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", normalized) if part.strip()]
    chunks: list[str] = []
    current = ""

    for paragraph in paragraphs:
        if len(current) + len(paragraph) + 2 <= max_chars:
            current = f"{current}\n\n{paragraph}".strip()
            continue
        if current:
            chunks.append(current)
            tail = current[-overlap:] if overlap else ""
            current = tail
        if len(paragraph) > max_chars:
            stride = max(max_chars - overlap, 1)
            for start in range(0, len(paragraph), stride):
                chunks.append(paragraph[start : start + max_chars].strip())
            current = ""
        else:
            current = f"{current}\n\n{paragraph}".strip()

    if current:
        chunks.append(current)
    return chunks


def load_markdown_file(path: Path, root: Path) -> list[DocumentChunk]:
    text = path.read_text(encoding="utf-8")
    title = path.stem.replace("-", " ").replace("_", " ").title()
    document_id = stable_id(str(path.relative_to(root)))
    chunks: list[DocumentChunk] = []

    sections = split_by_headers(text) or [(None, text)]
    chunk_index = 0
    for section_title, body in sections:
        for piece in chunk_section_text(body):
            content_for_embedding = f"{section_title}\n\n{piece}" if section_title else piece
            chunks.append(
                DocumentChunk(
                    id=stable_id(document_id, str(chunk_index), piece[:80]),
                    document_id=document_id,
                    title=title,
                    source_type="markdown",
                    source_path=str(path.relative_to(root)),
                    content=content_for_embedding,
                    section_title=section_title,
                    topic=infer_topic(content_for_embedding),
                )
            )
            chunk_index += 1
    return chunks


def _pdf_pages_pymupdf(path: Path) -> list[str] | None:
    try:
        import fitz  # type: ignore[import-not-found]
    except Exception:
        return None
    try:
        doc = fitz.open(str(path))
    except Exception:
        return None
    pages: list[str] = []
    for page in doc:
        try:
            text = page.get_text("text") or ""
        except Exception:
            text = ""
        pages.append(text)
    doc.close()
    return pages


def _pdf_pages_pypdf(path: Path) -> list[str] | None:
    try:
        from pypdf import PdfReader
    except Exception:
        return None
    try:
        reader = PdfReader(str(path))
    except Exception:
        return None
    return [page.extract_text() or "" for page in reader.pages]


def load_pdf_file(path: Path, root: Path) -> list[DocumentChunk]:
    pages = _pdf_pages_pymupdf(path) or _pdf_pages_pypdf(path) or []
    if not pages:
        return []

    title = path.stem
    document_id = stable_id(str(path.relative_to(root)))
    chunks: list[DocumentChunk] = []
    for page_index, page_text in enumerate(pages, start=1):
        for chunk_index, piece in enumerate(chunk_section_text(page_text)):
            chunks.append(
                DocumentChunk(
                    id=stable_id(document_id, str(page_index), str(chunk_index), piece[:80]),
                    document_id=document_id,
                    title=title,
                    source_type="pdf",
                    source_path=str(path.relative_to(root)),
                    content=piece,
                    section_title=None,
                    page_number=page_index,
                    topic=infer_topic(piece),
                )
            )
    return chunks


def load_default_corpus(root: Path | None = None) -> list[DocumentChunk]:
    root = root or repo_root()
    candidate_paths = [
        root / "README.md",
        root / "docs" / "architecture.md",
        root / "Executive Summary.pdf",
    ]
    candidate_paths.extend(sorted((root / "docs" / "domain").glob("*.md")))

    chunks: list[DocumentChunk] = []
    for path in candidate_paths:
        if not path.exists():
            continue
        if path.suffix.lower() == ".md":
            chunks.extend(load_markdown_file(path, root))
        elif path.suffix.lower() == ".pdf":
            chunks.extend(load_pdf_file(path, root))
    return chunks


def corpus_fingerprint(chunks: list[DocumentChunk]) -> str:
    hasher = hashlib.sha256()
    for chunk in sorted(chunks, key=lambda c: c.id):
        hasher.update(chunk.id.encode())
        hasher.update(b"|")
        hasher.update(chunk.content.encode("utf-8"))
        hasher.update(b"\n")
    return hasher.hexdigest()[:24]
