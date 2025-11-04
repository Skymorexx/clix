"""Audit logging implementation."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any


class AuditLogger:
    """Logs parsing operations for audit trail."""

    def __init__(self, log_file: str | Path = "audit.log"):
        """
        Initialize audit logger.

        Args:
            log_file: Path to audit log file
        """
        self.log_file = Path(log_file)
        self.log_file.parent.mkdir(parents=True, exist_ok=True)

    def log_parse_operation(
        self,
        file_name: str,
        file_type: str,
        schema_name: str | None,
        status: str,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """
        Log a parse operation.

        Args:
            file_name: Name of the parsed file
            file_type: Type of file (pdf, docx, etc.)
            schema_name: Schema used for parsing
            status: Operation status (success, error, etc.)
            metadata: Additional metadata
        """
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "operation": "parse",
            "file_name": file_name,
            "file_type": file_type,
            "schema": schema_name,
            "status": status,
            "metadata": metadata or {},
        }

        self._write_log(log_entry)

    def log_export_operation(
        self,
        export_format: str,
        file_path: str,
        record_count: int,
        status: str,
    ) -> None:
        """
        Log an export operation.

        Args:
            export_format: Format of export (json, excel, csv)
            file_path: Path to exported file
            record_count: Number of records exported
            status: Operation status
        """
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "operation": "export",
            "format": export_format,
            "file_path": file_path,
            "record_count": record_count,
            "status": status,
        }

        self._write_log(log_entry)

    def log_validation_operation(
        self,
        schema_name: str,
        is_valid: bool,
        error_count: int,
    ) -> None:
        """
        Log a validation operation.

        Args:
            schema_name: Schema used for validation
            is_valid: Whether validation passed
            error_count: Number of validation errors
        """
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "operation": "validation",
            "schema": schema_name,
            "is_valid": is_valid,
            "error_count": error_count,
        }

        self._write_log(log_entry)

    def _write_log(self, log_entry: dict[str, Any]) -> None:
        """
        Write log entry to file.

        Args:
            log_entry: Log entry to write
        """
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(log_entry, ensure_ascii=False) + "\n")

    def get_logs(
        self,
        operation: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> list[dict[str, Any]]:
        """
        Retrieve logs with optional filtering.

        Args:
            operation: Filter by operation type
            start_date: Filter by start date
            end_date: Filter by end date

        Returns:
            List of log entries
        """
        if not self.log_file.exists():
            return []

        logs = []
        with open(self.log_file, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    log_entry = json.loads(line.strip())

                    # Apply filters
                    if operation and log_entry.get("operation") != operation:
                        continue

                    timestamp = datetime.fromisoformat(log_entry["timestamp"])
                    if start_date and timestamp < start_date:
                        continue
                    if end_date and timestamp > end_date:
                        continue

                    logs.append(log_entry)
                except json.JSONDecodeError:
                    continue

        return logs
