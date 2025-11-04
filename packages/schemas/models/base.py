"""Base Pydantic models."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class FieldLayout(BaseModel):
    """Layout configuration for extracting values based on PDF coordinates."""

    page: int = Field(default=1, description="PDF page number (1-indexed)")
    bbox: list[float] | None = Field(
        default=None,
        description="Absolute bounding box [x0, top, x1, bottom] in PDF units",
    )
    anchor_text: str | None = Field(
        default=None,
        description="Anchor text to locate before applying offset/size",
    )
    anchor_regex: str | None = Field(
        default=None,
        description="Regex pattern alternative to anchor_text",
    )
    anchor_tolerance: float = Field(
        default=15.0,
        description="Tolerance used when matching anchors (in PDF units)",
    )
    offset_x: float | None = Field(
        default=None,
        description="Horizontal offset from anchor in PDF units",
    )
    offset_y: float | None = Field(
        default=None,
        description="Vertical offset from anchor in PDF units",
    )
    width: float | None = Field(
        default=None,
        description="Width of extraction area relative to anchor in PDF units",
    )
    height: float | None = Field(
        default=None,
        description="Height of extraction area relative to anchor in PDF units",
    )


class BaseField(BaseModel):
    """Base model for a schema field definition."""

    name: str = Field(..., description="Field name")
    type: str = Field(..., description="Field type (string, number, date, email, etc.)")
    required: bool = Field(default=False, description="Whether field is required")
    description: str | None = Field(default=None, description="Field description")
    default: Any | None = Field(default=None, description="Default value")
    validation: dict[str, Any] | None = Field(
    default=None, description="Validation rules (min, max, pattern, etc.)"
    )
    excel_column: str | None = Field(default=None, description="Excel column header name")
    layout: FieldLayout | None = Field(
        default=None,
        description="Optional layout configuration for anchor/bounding-box extraction",
    )


class BaseSchema(BaseModel):
    """Base model for a schema definition."""

    name: str = Field(..., description="Schema name")
    version: str = Field(default="1.0.0", description="Schema version")
    description: str | None = Field(default=None, description="Schema description")
    fields: list[BaseField] = Field(default_factory=list, description="List of fields")
    created_at: datetime | None = Field(default=None, description="Creation timestamp")
    updated_at: datetime | None = Field(default=None, description="Last update timestamp")


class ParsedDocument(BaseModel):
    """Base model for a parsed document."""

    file_name: str
    file_type: str
    schema_name: str | None = None
    parsed_at: datetime = Field(default_factory=datetime.utcnow)
    data: dict[str, Any]
    metadata: dict[str, Any] = Field(default_factory=dict)
