"""Document ingestion pipeline — parse .docx and .pdf into Clause records."""
from .docx_parser import parse_docx, ParsedClause
from .pdf_parser import parse_pdf
from .pipeline import ingest_document, parse_file_clauses

__all__ = ["parse_docx", "parse_pdf", "ParsedClause", "ingest_document", "parse_file_clauses"]
