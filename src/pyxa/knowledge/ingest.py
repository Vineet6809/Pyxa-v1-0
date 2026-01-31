
import os
from pathlib import Path
from typing import List, Optional
import logging

try:
    import pypdf
except ImportError:
    pypdf = None

try:
    import docx
except ImportError:
    docx = None

logger = logging.getLogger(__name__)

class FileIngester:
    """
    Handles local file ingestion and text extraction (PDF, DOCX, TXT/MD/PY).
    """
    
    @staticmethod
    def parse_pdf(path: str) -> str:
        """Extract text from PDF page by page."""
        if not pypdf:
            logger.error("pypdf not installed.")
            return ""
            
        text_content = []
        try:
            with open(path, 'rb') as f:
                reader = pypdf.PdfReader(f)
                for page in reader.pages:
                    text_content.append(page.extract_text() or "")
            return "\n".join(text_content)
        except Exception as e:
            logger.error(f"Error parsing PDF {path}: {e}")
            return ""

    @staticmethod
    def parse_docx(path: str) -> str:
        """Extract text from DOCX (paragraphs)."""
        if not docx:
            logger.error("python-docx not installed.")
            return ""
            
        try:
            doc = docx.Document(path)
            return "\n".join([para.text for para in doc.paragraphs])
        except Exception as e:
            logger.error(f"Error parsing DOCX {path}: {e}")
            return ""

    @staticmethod
    def parse_text(path: str) -> str:
        """Read plain text/code files (UTF-8)."""
        try:
            return Path(path).read_text(encoding='utf-8', errors='ignore')
        except Exception as e:
            logger.error(f"Error parsing text file {path}: {e}")
            return ""
            
    @staticmethod
    def chunk_text(text: str, size: int = 500, overlap: int = 50) -> List[str]:
        """Split text into overlapping chunks."""
        if not text:
            return []
            
        chunks = []
        start = 0
        text_len = len(text)
        
        while start < text_len:
            end = min(start + size, text_len)
            chunk = text[start:end]
            chunks.append(chunk)
            
            if end == text_len:
                break
                
            start += size - overlap
            
        return chunks

    @staticmethod
    def ingest_file(path: str) -> str:
        """Router for parsing files based on extension."""
        p = Path(path)
        ext = p.suffix.lower()
        
        if ext == '.pdf':
            return FileIngester.parse_pdf(path)
        elif ext in ['.docx', '.doc']:
            return FileIngester.parse_docx(path)
        elif ext in ['.txt', '.md', '.py', '.json', '.yaml', '.yml', '.log']:
            return FileIngester.parse_text(path)
        else:
            logger.warning(f"Unsupported file type: {ext}")
            return ""
