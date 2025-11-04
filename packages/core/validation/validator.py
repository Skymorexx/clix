"""Data validation implementation."""

from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any

from packages.schemas import get_schema_by_name
from packages.schemas.models.base import BaseField, BaseSchema


class ValidationError(Exception):
    """Custom exception for validation errors."""

    pass


class DataValidator:
    """Validates parsed data against schema rules."""

    DEFAULT_DATE_FORMATS = [
        "%Y-%m-%d",
        "%d.%m.%Y",
        "%d/%m/%Y",
        "%d-%m-%Y",
        "%Y/%m/%d",
    ]

    def __init__(self, schema_name: str | None = None):
        """
        Initialize data validator.

        Args:
            schema_name: Name of the schema to validate against
        """
        self.schema_name = schema_name
        self.schema: BaseSchema | None = get_schema_by_name(schema_name) if schema_name else None

    def validate(self, data: dict[str, Any]) -> tuple[bool, list[str]]:
        """
        Validate data against schema.

        Args:
            data: Data to validate

        Returns:
            Tuple of (is_valid, list of error messages)
        """
        if not self.schema:
            return True, []

        errors: list[str] = []

        for field in self.schema.fields:
            value = data.get(field.name)
            is_missing = value in (None, "")

            if field.required and is_missing:
                errors.append(f"{field.excel_column or field.name} alanı zorunludur.")
                continue

            if is_missing:
                continue

            valid, message = self._validate_field(field, value)
            if not valid and message:
                errors.append(f"{field.excel_column or field.name}: {message}")

        return len(errors) == 0, errors

    def _validate_field(self, field: BaseField, value: Any) -> tuple[bool, str | None]:
        """
        Validate a single field using schema definition.

        Args:
            field: Field definition from schema
            value: Value to validate

        Returns:
            Tuple of (is_valid, error_message)
        """
        validators = {
            "string": self._validate_string,
            "text": self._validate_string,
            "email": self._validate_email,
            "phone": self._validate_phone,
            "number": self._validate_number,
            "integer": self._validate_number,
            "float": self._validate_number,
            "date": self._validate_date,
        }

        field_type = field.type.lower().strip()
        validator = validators.get(field_type, self._validate_string)

        return validator(field, value)

    def _validate_string(self, field: BaseField, value: Any) -> tuple[bool, str | None]:
        str_value = str(value).strip()

        rules = field.validation or {}
        min_length = rules.get("min_length")
        max_length = rules.get("max_length")
        pattern = rules.get("pattern")
        allowed_values = rules.get("allowed_values")

        if min_length is not None and len(str_value) < int(min_length):
            return False, f"en az {min_length} karakter olmalıdır."

        if max_length is not None and len(str_value) > int(max_length):
            return False, f"en fazla {max_length} karakter olmalıdır."

        if allowed_values:
            # Allow both exact matches and case-insensitive matches when configured
            if str_value not in allowed_values and str_value.lower() not in {
                str(option).lower() for option in allowed_values
            }:
                return False, f"değer {allowed_values} seçeneklerinden biri olmalıdır."

        if pattern:
            regex = re.compile(pattern)
            if not regex.match(str_value):
                return False, "geçersiz format."

        return True, None

    def _validate_email(self, field: BaseField, value: Any) -> tuple[bool, str | None]:
        str_value = str(value).strip()
        email_pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"

        if not re.match(email_pattern, str_value):
            return False, "geçerli bir e-posta adresi olmalıdır."

        return self._validate_string(field, value)

    def _validate_phone(self, field: BaseField, value: Any) -> tuple[bool, str | None]:
        str_value = str(value).strip()
        digits_only = re.sub(r"[^\d]", "", str_value)

        if len(digits_only) < 10:
            return False, "geçerli bir telefon numarası olmalıdır."

        return self._validate_string(field, value)

    def _validate_number(self, field: BaseField, value: Any) -> tuple[bool, str | None]:
        str_value = str(value).strip()

        try:
            number = float(str_value.replace(",", "."))
        except ValueError:
            return False, "sayısal bir değer olmalıdır."

        rules = field.validation or {}
        min_value = rules.get("min")
        max_value = rules.get("max")

        if min_value is not None and number < float(min_value):
            return False, f"en az {min_value} olmalıdır."

        if max_value is not None and number > float(max_value):
            return False, f"en fazla {max_value} olmalıdır."

        return True, None

    def _validate_date(self, field: BaseField, value: Any) -> tuple[bool, str | None]:
        if isinstance(value, (datetime, date)):
            return True, None

        str_value = str(value).strip().lower()

        if str_value in {"", "today", "bugün"}:
            return True, None

        rules = field.validation or {}
        preferred_format = rules.get("format")

        formats_to_try = list(self.DEFAULT_DATE_FORMATS)
        if preferred_format:
            custom_format = self._translate_date_format(preferred_format)
            if custom_format not in formats_to_try:
                formats_to_try.insert(0, custom_format)

        raw_value = str(value).strip()
        for fmt in formats_to_try:
            try:
                datetime.strptime(raw_value, fmt)
                return True, None
            except ValueError:
                continue

        return False, "geçerli bir tarih olmalıdır."

    @staticmethod
    def _translate_date_format(format_string: str) -> str:
        """
        Translate human friendly date formats (e.g. DD/MM/YYYY) to strptime format codes.

        Args:
            format_string: Format definition from schema

        Returns:
            strptime compatible format string
        """
        replacements = {
            "DD": "%d",
            "MM": "%m",
            "YYYY": "%Y",
            "YY": "%y",
        }

        translated = format_string
        for key, value in replacements.items():
            translated = translated.replace(key, value)

        return translated
