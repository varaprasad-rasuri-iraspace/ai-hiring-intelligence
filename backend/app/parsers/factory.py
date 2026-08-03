"""Factory for creating appropriate parser based on file type"""

from pathlib import Path
from app.parsers.base import ResumeParser, ParsedResume
from app.parsers.pdf_parser import PDFParser
from app.parsers.docx_parser import DOCXParser


# Registry of parsers
_PARSERS: list[ResumeParser] = [
    PDFParser(),
    DOCXParser(),
]


def get_parser_for_file(file_path: str) -> ResumeParser | None:
    """Get the appropriate parser for a given file path"""
    
    path = Path(file_path)
    
    for parser in _PARSERS:
        if parser.can_parse(str(path)):
            return parser
    
    return None


async def parse_resume(file_path: str) -> ParsedResume:
    """Parse a resume file using the appropriate parser"""
    
    parser = get_parser_for_file(file_path)
    
    if parser is None:
        # Return empty parsed result if no parser found
        return ParsedResume(
            parse_warnings=[f"No parser found for file: {file_path}"]
        )
    
    return await parser.parse(file_path)


def get_supported_extensions() -> list[str]:
    """Get list of all supported file extensions"""
    extensions = []
    for parser in _PARSERS:
        extensions.extend(parser.supported_extensions)
    return list(set(extensions))
