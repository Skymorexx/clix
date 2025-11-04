"""Parse endpoints for processing documents."""

from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, HTTPException, UploadFile, status
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

try:
    from app.core.config import settings
except ModuleNotFoundError:
    from apps.api.app.core.config import settings

from packages.core.parsers import DOCXParser, ExcelParser, PDFParser
from packages.core.mapping import FieldMapper
from packages.core.validation import DataValidator
from packages.core.audit import AuditLogger

router = APIRouter()

# Initialize audit logger
audit_logger = AuditLogger("logs/audit.log")


@router.post("/pdf")
async def parse_pdf(
    file: UploadFile = File(...),
    schema_name: str | None = None,
    use_ocr: bool = False,
) -> Any:
    """
    Parse PDF file and extract structured data.

    Args:
        file: PDF file to parse
        schema_name: Optional schema name for field mapping
        use_ocr: Enable OCR for scanned PDFs

    Returns:
        Parsed data in JSON format
    """
    # Validate file extension
    if not file.filename or not file.filename.endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are allowed",
        )

    # Check file size
    content = await file.read()
    if len(content) > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size exceeds {settings.MAX_UPLOAD_SIZE} bytes",
        )

    try:
        # Initialize parser
        parser = PDFParser(
            ocr_enabled=use_ocr or settings.OCR_ENABLED,
            ocr_language=settings.OCR_LANGUAGE,
        )

        # Parse PDF
        if use_ocr:
            try:
                parsed_data = parser.parse_with_ocr(content)
            except ImportError as ie:
                # Fallback to regular parsing if OCR dependencies are missing
                print(f"Warning: OCR requested but dependencies missing: {ie}")
                print("Falling back to regular text extraction...")
                parsed_data = parser.parse(content, schema_name=schema_name)
                parsed_data["ocr_warning"] = "OCR istendi ancak Poppler kurulu değil. Normal metin çıkarma kullanıldı."
            except Exception as ocr_error:
                print(f"Warning: OCR failed: {ocr_error}")
                print("Falling back to regular text extraction...")
                parsed_data = parser.parse(content, schema_name=schema_name)
                parsed_data["ocr_warning"] = f"OCR başarısız oldu: {str(ocr_error)}. Normal metin çıkarma kullanıldı."
        else:
            parsed_data = parser.parse(content, schema_name=schema_name)

        # Map fields if schema is provided
        if schema_name:
            mapper = FieldMapper(schema_name=schema_name)
            mapped_result = mapper.map_fields(parsed_data)

            # Validate mapped data
            validator = DataValidator(schema_name=schema_name)
            is_valid, errors = validator.validate(mapped_result["data"])
            audit_logger.log_validation_operation(
                schema_name=schema_name or "unknown", is_valid=is_valid, error_count=len(errors)
            )

            result = {
                "status": "success",
                "filename": file.filename,
                "schema": schema_name,
                "parsed_data": parsed_data,
                "mapped_data": mapped_result,
                "validation": {"is_valid": is_valid, "errors": errors},
            }
        else:
            result = {
                "status": "success",
                "filename": file.filename,
                "schema": None,
                "parsed_data": parsed_data,
            }

        # Log to audit
        audit_logger.log_parse_operation(
            file_name=file.filename,
            file_type="pdf",
            schema_name=schema_name,
            status="success",
            metadata={"file_size": len(content), "ocr_used": use_ocr},
        )

        return JSONResponse(
            content=jsonable_encoder(result),
            media_type="application/json; charset=utf-8"
        )

    except Exception as e:
        # Log error to audit
        audit_logger.log_parse_operation(
            file_name=file.filename or "unknown",
            file_type="pdf",
            schema_name=schema_name,
            status="error",
            metadata={"error": str(e)},
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error parsing PDF: {str(e)}",
        )


@router.post("/docx")
async def parse_docx(
    file: UploadFile = File(...),
    schema_name: str | None = None,
) -> Any:
    """
    Parse DOCX file and extract structured data.

    Args:
        file: DOCX file to parse
        schema_name: Optional schema name for field mapping

    Returns:
        Parsed data in JSON format
    """
    # Validate file extension
    if not file.filename or not file.filename.endswith(".docx"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only DOCX files are allowed",
        )

    # Check file size
    content = await file.read()
    if len(content) > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size exceeds {settings.MAX_UPLOAD_SIZE} bytes",
        )

    try:
        # Initialize parser
        parser = DOCXParser()

        # Parse DOCX
        parsed_data = parser.parse(content, schema_name=schema_name)

        # Map fields if schema is provided
        if schema_name:
            mapper = FieldMapper(schema_name=schema_name)
            mapped_result = mapper.map_fields(parsed_data)

            # Validate mapped data
            validator = DataValidator(schema_name=schema_name)
            is_valid, errors = validator.validate(mapped_result["data"])
            audit_logger.log_validation_operation(
                schema_name=schema_name or "unknown", is_valid=is_valid, error_count=len(errors)
            )

            result = {
                "status": "success",
                "filename": file.filename,
                "schema": schema_name,
                "parsed_data": parsed_data,
                "mapped_data": mapped_result,
                "validation": {"is_valid": is_valid, "errors": errors},
            }
        else:
            result = {
                "status": "success",
                "filename": file.filename,
                "schema": None,
                "parsed_data": parsed_data,
            }

        # Log to audit
        audit_logger.log_parse_operation(
            file_name=file.filename,
            file_type="docx",
            schema_name=schema_name,
            status="success",
            metadata={"file_size": len(content)},
        )

        return JSONResponse(
            content=jsonable_encoder(result),
            media_type="application/json; charset=utf-8"
        )

    except Exception as e:
        # Log error to audit
        audit_logger.log_parse_operation(
            file_name=file.filename or "unknown",
            file_type="docx",
            schema_name=schema_name,
            status="error",
            metadata={"error": str(e)},
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error parsing DOCX: {str(e)}",
        )


@router.post("/excel")
async def parse_excel(
    file: UploadFile = File(...),
    schema_name: str | None = None,
) -> Any:
    """
    Parse Excel file and extract structured data.

    Args:
        file: Excel file to parse (.xlsx or .xls)
        schema_name: Optional schema name for field mapping

    Returns:
        Parsed data in JSON format
    """
    # Validate file extension
    if not file.filename or not (
        file.filename.endswith(".xlsx") or file.filename.endswith(".xls")
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only Excel files (.xlsx, .xls) are allowed",
        )

    # Check file size
    content = await file.read()
    if len(content) > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size exceeds {settings.MAX_UPLOAD_SIZE} bytes",
        )

    try:
        # Initialize parser
        parser = ExcelParser()

        # Parse Excel
        parsed_data = parser.parse(content, schema_name=schema_name)

        # Map fields if schema is provided
        if schema_name:
            mapper = FieldMapper(schema_name=schema_name)
            mapped_result = mapper.map_fields(parsed_data)

            # Validate mapped data
            validator = DataValidator(schema_name=schema_name)
            is_valid, errors = validator.validate(mapped_result["data"])
            audit_logger.log_validation_operation(
                schema_name=schema_name or "unknown", is_valid=is_valid, error_count=len(errors)
            )

            result = {
                "status": "success",
                "filename": file.filename,
                "schema": schema_name,
                "parsed_data": parsed_data,
                "mapped_data": mapped_result,
                "validation": {"is_valid": is_valid, "errors": errors},
            }
        else:
            result = {
                "status": "success",
                "filename": file.filename,
                "schema": None,
                "parsed_data": parsed_data,
            }

        # Log to audit
        audit_logger.log_parse_operation(
            file_name=file.filename,
            file_type="excel",
            schema_name=schema_name,
            status="success",
            metadata={"file_size": len(content)},
        )

        return JSONResponse(
            content=jsonable_encoder(result),
            media_type="application/json; charset=utf-8"
        )

    except Exception as e:
        # Log error to audit
        audit_logger.log_parse_operation(
            file_name=file.filename or "unknown",
            file_type="excel",
            schema_name=schema_name,
            status="error",
            metadata={"error": str(e)},
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error parsing Excel: {str(e)}",
        )


@router.post("/batch")
async def parse_batch(
    files: list[UploadFile] = File(...),
    schema_name: str | None = None,
    use_ocr: bool = False,
) -> Any:
    """
    Parse multiple files in batch.

    Args:
        files: List of files to parse
        schema_name: Optional schema name for field mapping
        use_ocr: Enable OCR for scanned PDFs

    Returns:
        Batch parsing results
    """
    results = []
    errors = []

    for file in files:
        try:
            # Determine file type
            if not file.filename:
                errors.append({"filename": "unknown", "error": "No filename provided"})
                continue

            file_ext = file.filename.split(".")[-1].lower()

            # Read content
            content = await file.read()

            # Check file size
            if len(content) > settings.MAX_UPLOAD_SIZE:
                errors.append(
                    {
                        "filename": file.filename,
                        "error": f"File size exceeds {settings.MAX_UPLOAD_SIZE} bytes",
                    }
                )
                continue

            # Parse based on file type
            if file_ext == "pdf":
                parser = PDFParser(
                    ocr_enabled=use_ocr or settings.OCR_ENABLED,
                    ocr_language=settings.OCR_LANGUAGE,
                )
                if use_ocr:
                    parsed_data = parser.parse_with_ocr(content)
                else:
                    parsed_data = parser.parse(content, schema_name=schema_name)

            elif file_ext == "docx":
                parser = DOCXParser()
                parsed_data = parser.parse(content, schema_name=schema_name)

            elif file_ext in ["xlsx", "xls"]:
                parser = ExcelParser()
                parsed_data = parser.parse(content, schema_name=schema_name)

            else:
                errors.append(
                    {"filename": file.filename, "error": f"Unsupported file type: {file_ext}"}
                )
                continue

            # Map fields if schema is provided
            if schema_name:
                mapper = FieldMapper(schema_name=schema_name)
                mapped_result = mapper.map_fields(parsed_data)

                # Validate mapped data
                validator = DataValidator(schema_name=schema_name)
                is_valid, validation_errors = validator.validate(mapped_result["data"])
                audit_logger.log_validation_operation(
                    schema_name=schema_name or "unknown",
                    is_valid=is_valid,
                    error_count=len(validation_errors),
                )

                file_result = {
                    "filename": file.filename,
                    "status": "success",
                    "parsed_data": parsed_data,
                    "mapped_data": mapped_result,
                    "validation": {"is_valid": is_valid, "errors": validation_errors},
                }
            else:
                file_result = {
                    "filename": file.filename,
                    "status": "success",
                    "parsed_data": parsed_data,
                }

            results.append(file_result)

            # Log success
            audit_logger.log_parse_operation(
                file_name=file.filename,
                file_type=file_ext,
                schema_name=schema_name,
                status="success",
                metadata={"batch": True, "file_size": len(content)},
            )

        except Exception as e:
            errors.append({"filename": file.filename, "error": str(e)})

            # Log error
            audit_logger.log_parse_operation(
                file_name=file.filename or "unknown",
                file_type=file_ext if file.filename else "unknown",
                schema_name=schema_name,
                status="error",
                metadata={"batch": True, "error": str(e)},
            )

    return JSONResponse(
        content=jsonable_encoder(
            {
                "status": "completed",
                "total_files": len(files),
                "successful": len(results),
                "failed": len(errors),
                "results": results,
                "errors": errors,
            }
        )
    )
