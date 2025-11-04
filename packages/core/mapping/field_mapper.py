"""Field mapping implementation."""

import re
from datetime import datetime
from typing import Any

from packages.schemas import get_schema_by_name


class FieldMapper:
    """Maps extracted data to schema fields."""

    def __init__(self, schema_name: str | None = None):
        """
        Initialize field mapper.

        Args:
            schema_name: Name of the schema to use for mapping
        """
        self.schema_name = schema_name

    def map_fields(self, extracted_data: dict[str, Any]) -> dict[str, Any]:
        """
        Map extracted data to schema fields.

        Args:
            extracted_data: Raw extracted data from parser

        Returns:
            Mapped data according to schema
        """
        mapped_data = {}

        # Get key-value pairs from extracted data
        key_value_pairs = extracted_data.get("key_value_pairs", {})
        form_fields = extracted_data.get("form_fields", {})
        layout_values = extracted_data.get("layout_values", {})

        layout_flat: dict[str, Any] = {}
        if isinstance(layout_values, dict):
            for key, value in layout_values.items():
                if isinstance(value, dict) and "value" in value:
                    layout_flat[key] = value["value"]
                else:
                    layout_flat[key] = value

        # Combine all available data sources
        all_data = {**layout_flat, **key_value_pairs, **form_fields}

        if self.schema_name:
            # Load schema definition
            schema = get_schema_by_name(self.schema_name)

            if schema:
                # Map extracted fields to schema fields
                for field in schema.fields:
                    field_name = field.name
                    field_value = None

                    # Try to find matching field in extracted data
                    field_value = self._find_matching_value(field_name, all_data)

                    # Apply type conversion if needed
                    if field_value:
                        field_value = self._convert_value(field_value, field.type)

                    # Use default if no value found and default is specified
                    if field_value is None and field.default:
                        field_value = field.default

                    mapped_data[field_name] = field_value
            else:
                # Schema not found, use auto-detection
                mapped_data = self._auto_map_fields(all_data)
        else:
            # No schema specified, use auto-detection
            mapped_data = self._auto_map_fields(all_data)

        return {
            "mapped": True,
            "schema": self.schema_name,
            "data": mapped_data,
            "raw_data": all_data,
            "layout_matches": layout_values,
        }

    def _find_matching_value(self, field_name: str, data: dict[str, Any]) -> Any:
        """
        Find matching value for a field name in extracted data.

        Args:
            field_name: Target field name
            data: Extracted data dictionary

        Returns:
            Matching value or None
        """
        # Direct match
        if field_name in data:
            return data[field_name]

        # Try lowercase match
        field_lower = field_name.lower()
        for key, value in data.items():
            if key.lower() == field_lower:
                return value

        # Try partial match with common field name variations
        field_variations = self._get_field_variations(field_name)

        for variation in field_variations:
            for key, value in data.items():
                if variation in key.lower():
                    return value

        return None

    def _get_field_variations(self, field_name: str) -> list[str]:
        """
        Get common variations of a field name.

        Args:
            field_name: Original field name

        Returns:
            List of field name variations
        """
        variations = [field_name.lower()]

        # Common field name mappings (Turkish and English)
        mappings = {
            "full_name": ["ad soyad", "isim", "adı soyadı", "name", "tam ad", "hasta adı"],
            "ad_soyad": ["ad soyad", "isim", "adı soyadı", "name", "tam ad", "hasta adı"],
            "email": ["e-posta", "eposta", "e-mail", "email", "mail", "posta"],
            "eposta": ["e-posta", "eposta", "e-mail", "email", "mail", "posta"],
            "phone": ["telefon", "tel", "phone", "gsm", "cep", "mobil"],
            "telefon": ["telefon", "tel", "phone", "gsm", "cep", "mobil"],
            "address": ["adres", "address", "ikamet", "ikametgah"],
            "adres": ["adres", "address", "ikamet", "ikametgah"],
            "city": ["şehir", "sehir", "city", "il"],
            "birth_date": ["doğum tarihi", "dogum tarihi", "birth date", "doğum", "d.tarihi", "do um tarihi"],
            "dogum_tarihi": ["doğum tarihi", "dogum tarihi", "birth date", "doğum", "d.tarihi", "do um tarihi"],
            "submission_date": ["tarih", "gönderim tarihi", "date", "form tarihi", "kayıt tarihi"],
            "kayit_tarihi": ["tarih", "kayıt tarihi", "kayit tarihi", "gönderim tarihi", "date", "form tarihi"],
            "postal_code": ["posta kodu", "zip", "postal code"],
            "company_name": ["şirket adı", "firma", "company", "kurum"],
            "notes": ["notlar", "açıklama", "comments", "comment", "not", "ek bilgi"],
            "notlar": ["notlar", "açıklama", "comments", "comment", "not", "ek bilgi"],
            "kan_grubu": ["kan grubu", "kan grup", "blood type", "kan", "grubu"],
            "kronik_hastalik": ["kronik hastalık", "kronik hastalik", "chronic disease", "hastalık", "hastalik", "kronik"],
            "alerji": ["alerji", "alerjiler", "allergy", "allergies"],
        }

        # Add mappings for this field
        for standard_name, variants in mappings.items():
            if field_name.lower() == standard_name or field_name.lower() in variants:
                variations.extend(variants)
                break

        return list(set(variations))

    def _convert_value(self, value: Any, field_type: str) -> Any:
        """
        Convert value to specified field type.

        Args:
            value: Value to convert
            field_type: Target type

        Returns:
            Converted value
        """
        if value is None or value == "":
            return None

        try:
            if field_type == "string" or field_type == "text":
                return str(value).strip()

            elif field_type == "number":
                # Try to extract number from string
                number_str = re.sub(r"[^\d.-]", "", str(value))
                return float(number_str) if "." in number_str else int(number_str)

            elif field_type == "date":
                # Try common date formats
                date_formats = [
                    "%Y-%m-%d",
                    "%d.%m.%Y",
                    "%d/%m/%Y",
                    "%d-%m-%Y",
                    "%Y/%m/%d",
                ]
                for date_format in date_formats:
                    try:
                        return datetime.strptime(str(value).strip(), date_format).date()
                    except ValueError:
                        continue
                return None

            elif field_type == "email":
                # Basic email validation
                email_pattern = r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"
                match = re.search(email_pattern, str(value))
                return match.group(0) if match else None

            else:
                return str(value).strip()

        except Exception:
            return str(value).strip()

    def _auto_map_fields(self, data: dict[str, Any]) -> dict[str, Any]:
        """
        Automatically map fields without schema.

        Args:
            data: Extracted data

        Returns:
            Auto-mapped data
        """
        return data

    def auto_detect_fields(self, extracted_data: dict[str, Any]) -> dict[str, str]:
        """
        Automatically detect field types and names.

        Args:
            extracted_data: Raw extracted data

        Returns:
            Dictionary mapping detected field names to types
        """
        field_types = {}

        # Get key-value pairs
        key_value_pairs = extracted_data.get("key_value_pairs", {})

        for key, value in key_value_pairs.items():
            field_type = self._detect_field_type(key, value)
            field_types[key] = field_type

        return field_types

    def _detect_field_type(self, key: str, value: str) -> str:
        """
        Detect the type of a field based on its key and value.

        Args:
            key: Field name/key
            value: Field value

        Returns:
            Detected field type
        """
        key_lower = key.lower()
        value_str = str(value).strip()

        # Email detection
        if "mail" in key_lower or "e-posta" in key_lower or "eposta" in key_lower:
            return "email"
        if re.match(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", value_str):
            return "email"

        # Phone detection
        if "telefon" in key_lower or "tel" in key_lower or "phone" in key_lower:
            return "phone"
        if re.match(r"^[\d\s\-\(\)]+$", value_str) and len(value_str.replace(" ", "")) >= 10:
            return "phone"

        # Date detection
        if "tarih" in key_lower or "date" in key_lower or "doğum" in key_lower:
            return "date"
        # Check if value looks like a date
        date_patterns = [
            r"\d{4}-\d{2}-\d{2}",
            r"\d{2}\.\d{2}\.\d{4}",
            r"\d{2}/\d{2}/\d{4}",
        ]
        for pattern in date_patterns:
            if re.match(pattern, value_str):
                return "date"

        # Number detection
        if re.match(r"^-?\d+\.?\d*$", value_str):
            return "number"

        # Text/long text detection
        if len(value_str) > 100 or "\n" in value_str:
            return "text"

        # Default to string
        return "string"
