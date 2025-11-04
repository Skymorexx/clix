"""Excel parser implementation."""

import io
import re
from typing import Any

import openpyxl
from openpyxl import load_workbook


class ExcelParser:
    """Parser for Excel documents (.xlsx, .xls)."""

    def parse(self, content: bytes, schema_name: str | None = None) -> dict[str, Any]:
        """
        Parse Excel content and extract structured data.

        Args:
            content: Excel file content as bytes
            schema_name: Optional schema name for field mapping

        Returns:
            Parsed data dictionary
        """
        # Load workbook
        wb = load_workbook(io.BytesIO(content), data_only=True)

        # Extract sheets
        sheets = self._extract_sheets(wb)

        # Extract properties
        properties = self._extract_properties(wb)

        # Extract key-value pairs from sheets
        key_value_pairs = self._extract_key_value_pairs(sheets)

        result = {
            "sheets": sheets,
            "key_value_pairs": key_value_pairs,
            "properties": properties,
            "schema": schema_name,
        }

        return result

    def _extract_sheets(self, wb: openpyxl.Workbook) -> list[dict[str, Any]]:
        """
        Extract all sheets from workbook.

        Args:
            wb: Workbook object

        Returns:
            List of sheets with cell data
        """
        sheets = []

        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]

            # Extract data
            data = []
            for row in ws.iter_rows(values_only=True):
                # Convert row to list and handle None values
                row_data = [cell if cell is not None else "" for cell in row]
                # Skip completely empty rows
                if any(str(cell).strip() for cell in row_data):
                    data.append(row_data)

            sheets.append(
                {
                    "name": sheet_name,
                    "data": data,
                    "dimensions": str(ws.dimensions),
                }
            )

        return sheets

    def _extract_properties(self, wb: openpyxl.Workbook) -> dict[str, Any]:
        """
        Extract workbook properties.

        Args:
            wb: Workbook object

        Returns:
            Dictionary with workbook properties
        """
        props = wb.properties

        properties = {
            "title": props.title or "",
            "creator": props.creator or "",
            "created": str(props.created) if props.created else None,
            "modified": str(props.modified) if props.modified else None,
            "last_modified_by": props.lastModifiedBy or "",
        }

        return properties

    def _extract_key_value_pairs(self, sheets: list[dict[str, Any]]) -> dict[str, str]:
        """
        Extract key-value pairs from Excel sheets.

        Looks for adjacent cells where first cell looks like a label and second contains value.

        Args:
            sheets: List of sheet data

        Returns:
            Dictionary of extracted key-value pairs
        """
        key_value_pairs = {}

        for sheet in sheets:
            data = sheet.get("data", [])

            for row_idx, row in enumerate(data):
                # Look for key-value patterns in rows
                for col_idx in range(len(row) - 1):
                    cell_value = str(row[col_idx]).strip()
                    next_cell_value = str(row[col_idx + 1]).strip()

                    # Check if current cell looks like a label (ends with : or contains common field names)
                    if cell_value and next_cell_value:
                        # Pattern 1: "Label:" followed by value
                        if cell_value.endswith(":"):
                            key = cell_value[:-1].strip()
                            value = next_cell_value
                        # Pattern 2: Common field names
                        elif any(
                            term in cell_value.lower()
                            for term in [
                                "ad",
                                "soyad",
                                "isim",
                                "name",
                                "email",
                                "telefon",
                                "phone",
                                "adres",
                                "address",
                                "tarih",
                                "date",
                            ]
                        ):
                            key = cell_value
                            value = next_cell_value
                        else:
                            continue

                        # Clean up and store
                        key = re.sub(r"\s+", " ", key)
                        value = re.sub(r"\s+", " ", value)

                        if 1 <= len(value) <= 200 and key:
                            normalized_key = key.lower()
                            if normalized_key not in key_value_pairs:
                                key_value_pairs[normalized_key] = value

        return key_value_pairs
