"""Schema endpoints for listing available schemas."""

from typing import Any

from pydantic import BaseModel, Field, ValidationError

from fastapi import APIRouter, HTTPException, status
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

from packages.schemas import get_available_schemas, get_schema_by_name, save_schema
from packages.schemas.models.base import BaseField, BaseSchema

router = APIRouter()


class SchemaUpsertRequest(BaseModel):
    """Request body for creating or updating schema definitions."""

    name: str
    version: str = "1.0.0"
    description: str | None = None
    fields: list[BaseField] = Field(default_factory=list)
    overwrite: bool = False


@router.get("")
async def list_schemas() -> Any:
    """
    List all available schemas.

    Returns:
        List of schema names and descriptions
    """
    try:
        schemas = get_available_schemas()

        return JSONResponse(
            content=jsonable_encoder(
                {
                    "status": "success",
                    "schemas": schemas,
                }
            ),
            media_type="application/json; charset=utf-8"
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error listing schemas: {str(e)}",
        )


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_schema(request: SchemaUpsertRequest) -> Any:
    """
    Create or update a schema definition.

    Args:
        request: Schema definition payload
    """
    if not request.fields:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="En az bir alan tanımlamalısınız.",
        )

    try:
        schema_model = BaseSchema(
            name=request.name,
            version=request.version,
            description=request.description,
            fields=request.fields,
        )

        save_schema(
            schema_model.model_dump(mode="json", exclude_none=True),
            overwrite=request.overwrite,
        )

        return JSONResponse(
            status_code=status.HTTP_201_CREATED,
            content=jsonable_encoder(
                {
                    "status": "success",
                    "schema": schema_model.model_dump(mode="json", exclude_none=True),
                    "message": (
                        "Schema güncellendi." if request.overwrite else "Schema kaydedildi."
                    ),
                }
            ),
            media_type="application/json; charset=utf-8"
        )

    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"message": "Schema doğrulama hatası", "errors": e.errors()},
        )
    except FileExistsError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Schema kaydedilirken hata oluştu: {str(e)}",
        )


@router.get("/{schema_name}")
async def get_schema(schema_name: str) -> Any:
    """
    Get detailed information about a specific schema.

    Args:
        schema_name: Name of the schema

    Returns:
        Schema definition with field mappings
    """
    try:
        schema = get_schema_by_name(schema_name)

        if not schema:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Schema '{schema_name}' not found"
            )

        # Convert Pydantic model to dict
        schema_dict = schema.model_dump()

        # Convert fields to list of dicts
        schema_dict["fields"] = [field.model_dump() for field in schema.fields]

        return JSONResponse(
            content=jsonable_encoder(
                {
                    "status": "success",
                    "schema": schema_dict,
                }
            ),
            media_type="application/json; charset=utf-8"
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error getting schema: {str(e)}",
        )
