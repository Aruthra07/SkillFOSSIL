import shutil
from pathlib import Path
from typing import Any, Dict

from PIL import Image
from pypdf import PdfReader
from docx import Document as DocxDocument


class MediaProcessor:
    """Extracts verifiable metadata and text from uploaded files with honest capability checks."""

    def capabilities(self) -> Dict[str, Any]:
        has_ffmpeg = shutil.which("ffmpeg") is not None
        has_tesseract = shutil.which("tesseract") is not None
        return {
            "image_metadata_pillow": True,
            "pdf_text_pypdf": True,
            "docx_text_python_docx": True,
            "ffmpeg_available": has_ffmpeg,
            "tesseract_ocr_available": has_tesseract,
            "whisper_local_available": False,
        }

    def process_file(self, file_path: str, media_kind: str, title: str, description: str) -> Dict[str, Any]:
        path = Path(file_path)
        result: Dict[str, Any] = {
            "status": "processed",
            "notes": [],
            "extracted_text": "",
            "ocr_text": "",
            "caption": "",
            "summary": "",
            "width": None,
            "height": None,
            "duration_seconds": None,
            "page_count": 1,
        }

        if media_kind == "image":
            try:
                with Image.open(path) as img:
                    result["width"], result["height"] = img.size
                    result["caption"] = f"Image ({img.format}, {img.width}x{img.height}px): {title}"
                    result["notes"].append(f"Image dimensions verified via Pillow: {img.width}x{img.height}.")
            except Exception as exc:
                result["notes"].append(f"Image metadata read error: {exc}")
            if shutil.which("tesseract") is None:
                result["notes"].append("OCR binary (tesseract) not installed on host; indexed from user title, description, and metadata.")

        elif media_kind == "document":
            ext = path.suffix.lower()
            try:
                if ext == ".pdf":
                    reader = PdfReader(str(path))
                    pages = [page.extract_text() or "" for page in reader.pages]
                    result["page_count"] = max(1, len(pages))
                    result["extracted_text"] = "\n".join(pages).strip()
                    result["notes"].append(f"Extracted text across {result['page_count']} PDF page(s).")
                elif ext == ".docx":
                    doc = DocxDocument(str(path))
                    result["extracted_text"] = "\n".join(p.text for p in doc.paragraphs if p.text.strip()).strip()
                    result["notes"].append("Extracted paragraph text from DOCX document.")
                else:
                    result["extracted_text"] = path.read_text(encoding="utf-8", errors="replace").strip()
                    result["notes"].append("Indexed plain-text document contents.")
                if result["extracted_text"]:
                    result["summary"] = result["extracted_text"][:320]
            except Exception as exc:
                result["notes"].append(f"Document extraction notice: {exc}")

        elif media_kind in ("video", "audio"):
            if shutil.which("ffmpeg") is None:
                result["notes"].append(
                    f"{media_kind.title()} stored securely in private vault. FFmpeg/Whisper not installed on host; "
                    "indexed from title, description, and supplied transcript/notes."
                )
            else:
                result["notes"].append(f"{media_kind.title()} stored securely; FFmpeg detected for frame/audio inspection.")
            result["caption"] = f"{media_kind.title()} memory: {title}"

        if not result["summary"]:
            result["summary"] = description[:300] if description else f"Archived {media_kind}: {title}"

        return result


media_processor = MediaProcessor()
