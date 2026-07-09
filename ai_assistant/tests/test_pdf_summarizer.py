# nosec
"""Tests for the PDF summariser.

The real summarisation depends on external PDFs and the Anthropic API. The test
focuses on the fallback path: when the PDF cannot be read (e.g., file is empty
or ``PyPDF2`` is missing) the summariser should return a deterministic placeholder
string that includes the path.
"""

import os
from ai_assistant.features.pdf_summarizer import PDFSummarizer

def test_summarize_placeholder(tmp_path):
    # Create an empty dummy file; extraction will fallback to placeholder.
    pdf_file = tmp_path / "dummy.pdf"
    pdf_file.touch()
    summarizer = PDFSummarizer()
    summary = summarizer.summarize(str(pdf_file))
    assert isinstance(summary, str)
    # The placeholder either mentions inability to extract or returns a generic summary.
    assert "Could not extract PDF" in summary or "Summary of PDF" in summary
# Placeholder tests for PDF summarizer feature

import pytest
from ai_assistant.features.pdf_summarizer import PDFSummarizer

def test_pdf_summarizer_initialization(monkeypatch):
    # The real implementation may depend on external services; we just verify import works
    summarizer = PDFSummarizer()
    assert summarizer is not None
