"""Export endpoints for exporting parsed data."""

import io
import tempfile
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from packages.core.audit import AuditLogger
from packages.core.export import DataExporter

router = APIRouter()

audit_logger = AuditLogger("logs/audit.log")


class ExcelExportRequest(BaseModel):
    """Request model for Excel export."""

    data: list[dict[str, Any]]
    schema_name: str | None = None
    filename: str = "export.xlsx"


@router.post("/excel")
async def export_to_excel(request: ExcelExportRequest) -> Any:
    """
    Export parsed data to Excel format.

    Args:
        request: Excel export request with data and schema

    Returns:
        Excel file as download
    """
    if not request.data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No data provided for export",
        )

    try:
        exporter = DataExporter()

        # Create temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx") as tmp_file:
            temp_path = tmp_file.name

        # Export to Excel
        exporter.export_excel(
            data=request.data, file_path=temp_path, schema_name=request.schema_name
        )
        audit_logger.log_export_operation(
            export_format="excel",
            file_path=temp_path,
            record_count=len(request.data),
            status="success",
        )

        # Read the file and return as streaming response
        with open(temp_path, "rb") as f:
            excel_data = f.read()

        # Clean up temp file
        Path(temp_path).unlink()

        # Return as streaming response with proper headers
        return StreamingResponse(
            io.BytesIO(excel_data),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f'attachment; filename="{request.filename}"'
            },
        )

    except Exception as e:
        audit_logger.log_export_operation(
            export_format="excel",
            file_path="",  # No persistent file path in error case
            record_count=len(request.data),
            status=f"error: {str(e)}",
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error exporting to Excel: {str(e)}",
        )
