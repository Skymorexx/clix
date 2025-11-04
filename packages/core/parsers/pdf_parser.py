"""PDF parser implementation."""

import io
import re
from typing import Any, Iterable

import pdfplumber
from pypdf import PdfReader

from packages.schemas import get_schema_by_name
from packages.schemas.models.base import BaseSchema, FieldLayout


class PDFParser:
    """Parser for PDF documents with support for text extraction and form fields."""

    def __init__(self, ocr_enabled: bool = False, ocr_language: str = "tur+eng"):
        """
        Initialize PDF parser.

        Args:
            ocr_enabled: Enable OCR for scanned PDFs
            ocr_language: Language(s) for OCR (e.g., 'tur+eng')
        """
        self.ocr_enabled = ocr_enabled
        self.ocr_language = ocr_language

    def parse(self, content: bytes, schema_name: str | None = None) -> dict[str, Any]:
        """
        Parse PDF content and extract structured data.

        Args:
            content: PDF file content as bytes
            schema_name: Optional schema name for field mapping

        Returns:
            Parsed data dictionary
        """
        schema = get_schema_by_name(schema_name) if schema_name else None

        # Extract text content
        text_data = self._extract_text(content)

        # Extract form fields if available
        form_fields = self._extract_form_fields(content)

        # Extract metadata
        metadata = self._extract_metadata(content)

        # Extract key-value pairs from text
        key_value_pairs = self._extract_key_value_pairs(text_data)

        layout_values = (
            self._extract_layout_values(content, schema) if schema else {}
        )

        result = {
            "text": text_data,
            "form_fields": form_fields,
            "key_value_pairs": key_value_pairs,
            "metadata": metadata,
            "schema": schema_name,
            "layout_values": layout_values,
        }

        return result

    def _extract_text(self, content: bytes) -> dict[str, Any]:
        """
        Extract text from PDF using pdfplumber.

        Args:
            content: PDF file content

        Returns:
            Dictionary with extracted text and page information
        """
        pages_text = []
        tables = []

        with pdfplumber.open(io.BytesIO(content)) as pdf:
            for i, page in enumerate(pdf.pages):
                # Extract text
                page_text = page.extract_text() or ""
                pages_text.append({"page_number": i + 1, "text": page_text})

                # Extract tables if present
                page_tables = page.extract_tables()
                if page_tables:
                    for table_idx, table in enumerate(page_tables):
                        tables.append(
                            {
                                "page_number": i + 1,
                                "table_number": table_idx + 1,
                                "data": table,
                            }
                        )

        return {
            "pages": pages_text,
            "tables": tables,
            "total_pages": len(pages_text),
        }

    def _extract_form_fields(self, content: bytes) -> dict[str, Any]:
        """
        Extract fillable form fields from PDF using pypdf.

        Args:
            content: PDF file content

        Returns:
            Dictionary with form field names and values
        """
        form_data = {}

        try:
            pdf = PdfReader(io.BytesIO(content))

            if pdf.get_form_text_fields():
                form_data = pdf.get_form_text_fields()

        except Exception as e:
            # If form extraction fails, return empty dict
            print(f"Warning: Could not extract form fields: {e}")

        return form_data

    def _extract_metadata(self, content: bytes) -> dict[str, Any]:
        """
        Extract PDF metadata.

        Args:
            content: PDF file content

        Returns:
            Dictionary with metadata
        """
        metadata = {}

        try:
            pdf = PdfReader(io.BytesIO(content))
            if pdf.metadata:
                metadata = {
                    "title": pdf.metadata.get("/Title", ""),
                    "author": pdf.metadata.get("/Author", ""),
                    "subject": pdf.metadata.get("/Subject", ""),
                    "creator": pdf.metadata.get("/Creator", ""),
                    "producer": pdf.metadata.get("/Producer", ""),
                    "creation_date": pdf.metadata.get("/CreationDate", ""),
                }
        except Exception as e:
            print(f"Warning: Could not extract metadata: {e}")

        return metadata

    def _extract_key_value_pairs(self, text_data: dict[str, Any]) -> dict[str, str]:
        """
        Extract key-value pairs from text using pattern matching.

        Args:
            text_data: Extracted text data

        Returns:
            Dictionary of extracted key-value pairs
        """
        key_value_pairs = {}

        # Combine all page text
        all_text = "\n".join(page["text"] for page in text_data.get("pages", []))

        # Common patterns for key-value extraction
        patterns = [
            # "Key: Value" or "Key : Value"
            r"([A-Za-zğüşıöçĞÜŞİÖÇ\s]+)\s*:\s*([^\n:]+)",
            # "Key = Value"
            r"([A-Za-zğüşıöçĞÜŞİÖÇ\s]+)\s*=\s*([^\n=]+)",
            # "Key Value" (when key ends with specific words)
            r"(Ad[ı]?|Soyad[ı]?|İsim|E-?posta|Telefon|Adres|Şehir|Tarih)\s+([^\n]+)",
        ]

        for pattern in patterns:
            matches = re.finditer(pattern, all_text, re.IGNORECASE | re.MULTILINE)
            for match in matches:
                key = match.group(1).strip()
                value = match.group(2).strip()

                # Clean up key and value
                key = re.sub(r"\s+", " ", key)
                value = re.sub(r"\s+", " ", value)

                # Skip if value is too short or too long
                if 1 <= len(value) <= 200 and key:
                    # Normalize key to lowercase
                    normalized_key = key.lower()
                    if normalized_key not in key_value_pairs:
                        key_value_pairs[normalized_key] = value

        return key_value_pairs

    def _find_poppler_path(self) -> str | None:
        """
        Find Poppler installation path on Windows.

        Returns:
            Path to Poppler bin directory or None
        """
        import os
        from pathlib import Path

        # Common Poppler installation locations on Windows
        possible_paths = [
            r"C:\Program Files\poppler-25.07.0\Library\bin",  # User's installation
            r"C:\Program Files\poppler\Library\bin",
            r"C:\Program Files (x86)\poppler\Library\bin",
            r"C:\poppler\Library\bin",
            r"C:\Program Files\poppler-24.08.0\Library\bin",
            r"C:\Program Files\poppler-24.02.0\Library\bin",
            r"C:\poppler-24.08.0\Library\bin",
            r"C:\poppler-24.02.0\Library\bin",
        ]

        # Also check Program Files for any poppler installation
        program_files = [r"C:\Program Files", r"C:\Program Files (x86)"]
        for pf in program_files:
            if Path(pf).exists():
                for item in Path(pf).iterdir():
                    if "poppler" in item.name.lower():
                        bin_path = item / "Library" / "bin"
                        if bin_path.exists():
                            possible_paths.insert(0, str(bin_path))

        # Check C:\ root for poppler installations
        c_root = Path("C:\\")
        if c_root.exists():
            for item in c_root.iterdir():
                if item.is_dir() and "poppler" in item.name.lower():
                    bin_path = item / "Library" / "bin"
                    if bin_path.exists() and (bin_path / "pdftoppm.exe").exists():
                        possible_paths.insert(0, str(bin_path))

        # Check each path
        for path in possible_paths:
            path_obj = Path(path)
            if path_obj.exists() and (path_obj / "pdftoppm.exe").exists():
                return str(path_obj)

        return None

    def _extract_layout_values(
        self, content: bytes, schema: BaseSchema | None
    ) -> dict[str, Any]:
        """
        Extract values using layout configuration defined in schema.

        Args:
            content: PDF file content
            schema: Schema definition with layout metadata

        Returns:
            Dictionary mapping field names to extracted layout data
        """
        if not schema:
            return {}

        layout_results: dict[str, Any] = {}

        with pdfplumber.open(io.BytesIO(content)) as pdf:
            total_pages = len(pdf.pages)

            for field in schema.fields:
                layout: FieldLayout | None = getattr(field, "layout", None)
                if not layout:
                    continue

                page_index = max(layout.page - 1, 0)
                if page_index >= total_pages:
                    continue

                page = pdf.pages[page_index]
                extraction_result = None
                source = None
                bbox: Iterable[float] | None = None

                if layout.bbox and len(layout.bbox) == 4:
                    bbox = layout.bbox
                    extraction_result = self._extract_from_bbox(page, layout.bbox)
                    source = "bbox"
                else:
                    anchor_bbox = self._find_anchor_bbox(page, layout)
                    if anchor_bbox:
                        target_bbox = self._compute_target_bbox(anchor_bbox, layout)
                        if target_bbox:
                            bbox = target_bbox
                            extraction_result = self._extract_from_bbox(page, target_bbox)
                            source = "anchor"

                if extraction_result:
                    layout_results[field.name] = {
                        "value": extraction_result,
                        "page": layout.page,
                        "bbox": list(bbox) if bbox else None,
                        "source": source,
                    }

        return layout_results

    def _extract_from_bbox(self, page: pdfplumber.page.Page, bbox: Iterable[float]) -> str | None:
        """Extract text within a bounding box."""
        try:
            clipped = page.crop(bbox)
            text = clipped.extract_text() or ""
            return text.strip()
        except Exception:
            return None

    def _find_anchor_bbox(self, page: pdfplumber.page.Page, layout: FieldLayout) -> tuple[float, float, float, float] | None:
        """Locate anchor text on the page and return its bounding box."""
        tolerance = layout.anchor_tolerance or 15.0
        words = page.extract_words(
            use_text_flow=True,
            keep_blank_chars=False,
            x_tolerance=tolerance,
            y_tolerance=tolerance,
        )

        anchor = (layout.anchor_text or "").strip().lower()
        if not anchor and layout.anchor_regex:
            anchor = layout.anchor_regex.lower()

        if not anchor:
            return None

        anchor_tokens = anchor.split()
        token_count = len(anchor_tokens)

        for i in range(len(words) - token_count + 1):
            window_tokens = [words[j]["text"].lower() for j in range(i, i + token_count)]
            if " ".join(window_tokens) == " ".join(anchor_tokens):
                x0 = min(words[j]["x0"] for j in range(i, i + token_count))
                x1 = max(words[j]["x1"] for j in range(i, i + token_count))
                top = min(words[j]["top"] for j in range(i, i + token_count))
                bottom = max(words[j]["bottom"] for j in range(i, i + token_count))
                return (x0, top, x1, bottom)

        return None

    def _compute_target_bbox(
        self, anchor_bbox: tuple[float, float, float, float], layout: FieldLayout
    ) -> list[float] | None:
        """Compute the final extraction bounding box based on anchor and offsets."""
        if layout.width is None or layout.height is None:
            return None

        offset_x = layout.offset_x or 0.0
        offset_y = layout.offset_y or 0.0

        anchor_x0, anchor_top, _, _ = anchor_bbox

        x0 = anchor_x0 + offset_x
        top = anchor_top + offset_y
        x1 = x0 + layout.width
        bottom = top + layout.height

        return [x0, top, x1, bottom]

    def parse_with_ocr(self, content: bytes) -> dict[str, Any]:
        """
        Parse PDF with OCR support for scanned documents.

        Args:
            content: PDF file content

        Returns:
            Parsed data with OCR results
        """
        try:
            import cv2
            import numpy as np
            from pdf2image import convert_from_bytes
            from pytesseract import image_to_string

            # Find Poppler path automatically
            poppler_path = self._find_poppler_path()

            # Convert PDF to images
            if poppler_path:
                print(f"Using Poppler from: {poppler_path}")
                images = convert_from_bytes(content, poppler_path=poppler_path)
            else:
                # Try without explicit path (might work if in PATH)
                print("Poppler path not found, trying default...")
                images = convert_from_bytes(content)

            ocr_text = []
            for i, image in enumerate(images):
                # Convert PIL image to numpy array
                img_array = np.array(image)

                # Convert RGB to BGR for OpenCV
                img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)

                # Apply preprocessing for better OCR
                gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
                thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]

                # Perform OCR
                text = image_to_string(thresh, lang=self.ocr_language)

                ocr_text.append({"page_number": i + 1, "text": text})

            return {
                "text": {"pages": ocr_text, "tables": [], "total_pages": len(ocr_text)},
                "form_fields": {},
                "key_value_pairs": self._extract_key_value_pairs(
                    {"pages": ocr_text, "tables": [], "total_pages": len(ocr_text)}
                ),
                "metadata": {},
                "schema": None,
                "ocr_used": True,
            }

        except ImportError as e:
            raise ImportError(
                "OCR dependencies not installed. "
                "Install with: pip install pytesseract opencv-python-headless pdf2image"
            ) from e
        except Exception as e:
            raise RuntimeError(f"OCR processing failed: {e}") from e
