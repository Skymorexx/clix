"""Data export implementation."""

import json
from typing import Any
from datetime import datetime

import openpyxl
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from packages.schemas import get_schema_by_name


class DataExporter:
    """Exports parsed data to various formats."""

    def export_json(self, data: dict[str, Any], file_path: str) -> None:
        """
        Export data to JSON format.

        Args:
            data: Data to export
            file_path: Output file path
        """
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def export_excel(self, data: list[dict[str, Any]], file_path: str, schema_name: str | None = None) -> None:
        """
        Export data to Excel format with optional schema-based formatting.

        Args:
            data: List of records to export
            file_path: Output file path
            schema_name: Optional schema name for column headers
        """
        wb = Workbook()
        ws = wb.active
        ws.title = "Data"

        if not data:
            wb.save(file_path)
            return

        # Load schema if provided for better column headers
        schema = None
        if schema_name:
            schema = get_schema_by_name(schema_name)

        # Write headers
        if schema:
            # Use schema field names and excel_column names if available
            headers = []
            header_labels = []
            for field in schema.fields:
                headers.append(field.name)
                # Use excel_column if defined, otherwise use field name
                excel_column = getattr(field, 'excel_column', field.name)
                header_labels.append(excel_column)

            # Style header row
            ws.append(header_labels)
            for cell in ws[1]:
                cell.font = Font(bold=True, color="FFFFFF")
                cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
                cell.alignment = Alignment(horizontal="center", vertical="center")
        else:
            headers = list(data[0].keys())
            ws.append(headers)
            # Basic styling for headers
            for cell in ws[1]:
                cell.font = Font(bold=True)

        # Write data rows
        for record in data:
            if schema:
                # Use schema field order
                row = [record.get(header, "") for header in headers]
            else:
                row = [record.get(header, "") for header in headers]
            ws.append(row)

        # Auto-adjust column widths
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width

        wb.save(file_path)

    def export_csv(self, data: list[dict[str, Any]], file_path: str) -> None:
        """
        Export data to CSV format.

        Args:
            data: List of records to export
            file_path: Output file path
        """
        import csv

        if not data:
            return

        headers = list(data[0].keys())

        with open(file_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()
            writer.writerows(data)

    def export_xml(self, data: dict[str, Any], file_path: str) -> None:
        """
        Export data to XML format.

        Args:
            data: Data to export
            file_path: Output file path
        """
        # TODO: Implement XML export
        # Could use xml.etree.ElementTree or lxml
        raise NotImplementedError("XML export not yet implemented")
