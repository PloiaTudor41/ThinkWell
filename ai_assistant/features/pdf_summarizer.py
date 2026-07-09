# nosec
import os
import math
from pathlib import Path
from typing import List

# Optional: PyPDF2 is used for PDF text extraction. If unavailable, fallback to a placeholder.
try:
    from PyPDF2 import PdfReader
except Exception:  # pragma: no cover
    PdfReader = None

from ..ai.ai_client import AIClient


class PDFSummarizer:
    """Extract text from a PDF and summarise it via the configured LLM.

    The summariser reads the PDF, splits the text into manageable chunks (≈1500
    characters) and sends each chunk to the `AIClient` with a concise prompt.
    Chunk summaries are concatenated and a final summarisation pass is performed
    to produce a short, high‑level overview.
    """

    def __init__(self, model: str | None = None):
        # Allow callers to override the model used for summarisation.
        self.ai_client = AIClient(model=model)
        # Chunk size – tuned to stay comfortably below typical token limits.
        self.chunk_size = 1500

    def _extract_text(self, pdf_path: str) -> str:
        """Return the raw text of *pdf_path*.

        If ``PyPDF2`` is not available we fall back to a placeholder string so the
        rest of the UI continues to work.
        """
        if not PdfReader:
            return f"[Could not extract PDF text – PyPDF2 not installed]"
        try:
            reader = PdfReader(pdf_path)
            pages = []
            for page in reader.pages:
                txt = page.extract_text()
                if txt:
                    pages.append(txt)
            return "\n".join(pages)
        except Exception as exc:  # pragma: no cover
            return f"[Error reading PDF: {exc}]"

    def _chunk_text(self, text: str) -> List[str]:
        """Split *text* into a list of chunks of size ``self.chunk_size``.
        Simple whitespace‑preserving split – good enough for our use case.
        """
        if len(text) <= self.chunk_size:
            return [text]
        # Split on whitespace boundaries to avoid cutting words in half.
        chunks = []
        start = 0
        while start < len(text):
            end = min(start + self.chunk_size, len(text))
            # Backtrack to the previous whitespace if possible.
            if end < len(text):
                ws = text.rfind(" ", start, end)
                if ws != -1:
                    end = ws
            chunks.append(text[start:end].strip())
            start = end
        return chunks

    def _summarise_chunk(self, chunk: str) -> str:
        """Ask the LLM to summarise *chunk*.
        The prompt is deliberately short to keep token usage low.
        """
        prompt = (
            "Summarise the following excerpt in one or two concise sentences.\n\n"
            f"{chunk}\n"
        )
        try:
            reply = self.ai_client.chat_sync([{"role": "user", "content": prompt}])
            return reply.strip()
        except Exception as exc:  # pragma: no cover
            return f"[Summarisation error: {exc}]"

    def summarize(self, pdf_path: str) -> str:
        """Return a short high‑level summary of the PDF located at *pdf_path*.
        The method performs three steps:

        1. Extract raw text from the PDF.
        2. Chunk the text and obtain a per‑chunk summary.
        3. Combine the chunk summaries and run a final LLM pass to produce a
           concise overall summary.
        """
        raw_text = self._extract_text(pdf_path)
        if not raw_text or raw_text.startswith("[Error") or raw_text.startswith("[Could not"):
            # Propagate the placeholder/error directly – the UI will display it.
            return raw_text

        chunks = self._chunk_text(raw_text)
        chunk_summaries = [self._summarise_chunk(c) for c in chunks]
        combined = "\n".join(chunk_summaries)
        # Final summarisation pass.
        final_prompt = (
            "Based on the following bullet‑point summaries, produce a short overall "
            "summary (2‑3 sentences) of the PDF document.\n\n"
            f"{combined}\n"
        )
        try:
            final_summary = self.ai_client.chat_sync([{"role": "user", "content": final_prompt}])
            return final_summary.strip()
        except Exception as exc:  # pragma: no cover
            return f"[Final summarisation error: {exc}]"
