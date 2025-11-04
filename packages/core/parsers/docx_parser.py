"""DOCX parser implementation."""

import io
import re
from typing import Any

from docx import Document


class DOCXParser:
    """Parser for DOCX documents."""

    def parse(self, content: bytes, schema_name: str | None = None) -> dict[str, Any]:
        """
        Parse DOCX content and extract structured data.

        Args:
            content: DOCX file content as bytes
            schema_name: Optional schema name for field mapping

        Returns:
            Parsed data dictionary
        """
        doc = Document(io.BytesIO(content))

        # Extract paragraphs
        paragraphs = self._extract_paragraphs(doc)

        # Extract tables
        tables = self._extract_tables(doc)

        # Extract properties
        properties = self._extract_properties(doc)

        # Extract key-value pairs from paragraphs
        key_value_pairs = self._extract_key_value_pairs(paragraphs)

        result = {
            "paragraphs": paragraphs,
            "tables": tables,
            "key_value_pairs": key_value_pairs,
            "properties": properties,
            "schema": schema_name,
        }

        return result

    def _extract_paragraphs(self, doc: Document) -> list[dict[str, Any]]:
        """
        Extract all paragraphs from document.

        Args:
            doc: Document object

        Returns:
            List of paragraphs with text and style information
        """
        paragraphs = []

        for i, para in enumerate(doc.paragraphs):
            if para.text.strip():  # Skip empty paragraphs
                paragraphs.append(
                    {
                        "index": i,
                        "text": para.text,
                        "style": para.style.name if para.style else None,
                    }
                )

        return paragraphs

    def _extract_tables(self, doc: Document) -> list[dict[str, Any]]:
        """
        Extract all tables from document.

        Args:
            doc: Document object

        Returns:
            List of tables with cell data
        """
        tables = []

        for table_idx, table in enumerate(doc.tables):
            table_data = []

            for row in table.rows:
                row_data = [cell.text.strip() for cell in row.cells]
                table_data.append(row_data)

            tables.append({"table_number": table_idx + 1, "data": table_data})

        return tables

    def _extract_properties(self, doc: Document) -> dict[str, Any]:
        """
        Extract document properties.

        Args:
            doc: Document object

        Returns:
            Dictionary with document properties
        """
        core_props = doc.core_properties

        properties = {
            "title": core_props.title or "",
            "author": core_props.author or "",
            "subject": core_props.subject or "",
            "created": str(core_props.created) if core_props.created else None,
            "modified": str(core_props.modified) if core_props.modified else None,
        }

        return properties

    def _extract_key_value_pairs(self, paragraphs: list[dict[str, Any]]) -> dict[str, str]:
        """
        Extract key-value pairs from paragraphs.

        Args:
            paragraphs: List of paragraphs

        Returns:
            Dictionary of extracted key-value pairs
        """
        key_value_pairs = {}

        # Combine all paragraph text
        all_text = "\n".join(para["text"] for para in paragraphs)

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
