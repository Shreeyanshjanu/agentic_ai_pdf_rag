"""Session-local PDF extraction, page previews and lexical retrieval."""

import re
from dataclasses import dataclass
from threading import Lock

import pypdfium2 as pdfium
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from rank_bm25 import BM25Plus

MAX_MB = 20
MAX_PAGES = 300
MAX_CHARS = 1_000_000
# PDFium calls must not overlap, including calls from other Streamlit sessions.
_pdf_lock = Lock()


class DocumentError(ValueError):
    pass


def extract(data: bytes) -> list[str]:
    if len(data) > MAX_MB * 1024**2 or b"%PDF-" not in data[:1024]:
        raise DocumentError(f"Choose a valid PDF up to {MAX_MB} MB.")
    pages = []
    size = 0
    try:
        with _pdf_lock, pdfium.PdfDocument(data) as pdf:
            if len(pdf) > MAX_PAGES:
                raise DocumentError(f"Choose a PDF with at most {MAX_PAGES} pages.")
            for page in pdf:
                try:
                    textpage = page.get_textpage()
                    try:
                        text = " ".join(textpage.get_text_bounded().split())
                    finally:
                        textpage.close()
                finally:
                    page.close()
                size += len(text)
                if size > MAX_CHARS:
                    raise DocumentError(
                        "Too much text. Split the PDF into smaller files."
                    )
                pages.append(text)
    except DocumentError:
        raise
    except Exception as exc:
        raise DocumentError(
            "This PDF won't open. Try an unlocked, undamaged copy."
        ) from exc
    if not any(tokens(page) for page in pages):
        raise DocumentError("No selectable text found. Run OCR on scanned pages first.")
    return pages


def preview(data: bytes, number: int):
    with _pdf_lock, pdfium.PdfDocument(data) as pdf:
        page = pdf[number - 1]
        try:
            scale = min(2.0, 1500 / max(page.get_size()))
            bitmap = page.render(scale=scale)
            try:
                return bitmap.to_pil().copy()
            finally:
                bitmap.close()
        finally:
            page.close()


def tokens(text: str) -> list[str]:
    return re.findall(r"\w+[+#]*", text.casefold())


@dataclass
class PdfIndex:
    name: str
    data: bytes
    page_count: int
    chunks: list[Document]
    ranker: BM25Plus

    @classmethod
    def build(cls, name: str, data: bytes):
        pages = extract(data)
        splitter = RecursiveCharacterTextSplitter(chunk_size=1300, chunk_overlap=160)
        chunks = splitter.create_documents(
            pages, metadatas=[{"page": i + 1} for i in range(len(pages))]
        )
        return cls(
            name,
            data,
            len(pages),
            chunks,
            BM25Plus([tokens(c.page_content) for c in chunks], delta=0),
        )

    def search(self, query: str, limit: int = 8) -> list[Document]:
        scores = self.ranker.get_scores(set(tokens(query)))
        order = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
        page = re.search(r"\b(?:page|p\.)\s*(\d+)\b", query, re.IGNORECASE)
        if page:
            order.sort(key=lambda i: self.chunks[i].metadata["page"] != int(page[1]))
        elif len(order) > limit > 1 and (
            re.search(
                r"summari[sz]|overview|main (?:ideas|points)|key (?:points|takeaways)|what is (?:this|the (?:pdf|document)) about",
                query,
                re.IGNORECASE,
            )
            or not any(scores)
        ):
            # Sample the whole document instead of just the first pages.
            order = [round(i * (len(order) - 1) / (limit - 1)) for i in range(limit)]
        return [self.chunks[i] for i in order[:limit]]
