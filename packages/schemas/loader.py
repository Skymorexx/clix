"""Schema loader for YAML definitions."""

from pathlib import Path
from typing import Any

import yaml

from packages.schemas.models.base import BaseSchema

SCHEMAS_DIR = Path(__file__).parent / "definitions"
SCHEMAS_DIR.mkdir(parents=True, exist_ok=True)


def load_schema(schema_name: str) -> dict[str, Any] | None:
    """
    Load a schema definition from YAML file.

    Args:
        schema_name: Name of the schema (without .yaml extension)

    Returns:
        Schema dictionary or None if not found
    """
    schema_file = SCHEMAS_DIR / f"{schema_name}.yaml"

    if not schema_file.exists():
        return None

    with open(schema_file, "r", encoding="utf-8") as f:
        schema_data = yaml.safe_load(f)

    return schema_data


def get_schema_by_name(schema_name: str) -> BaseSchema | None:
    """
    Load and parse a schema into a BaseSchema model.

    Args:
        schema_name: Name of the schema

    Returns:
        BaseSchema instance or None if not found
    """
    schema_data = load_schema(schema_name)

    if not schema_data:
        return None

    try:
        return BaseSchema(**schema_data)
    except Exception as e:
        print(f"Error parsing schema {schema_name}: {e}")
        return None


def get_available_schemas() -> list[dict[str, str]]:
    """
    Get list of available schema definitions.

    Returns:
        List of dictionaries with schema metadata
    """
    if not SCHEMAS_DIR.exists():
        return []

    schemas = []

    for schema_file in SCHEMAS_DIR.glob("*.yaml"):
        schema_data = load_schema(schema_file.stem)

        if schema_data:
            schemas.append(
                {
                    "name": schema_data.get("name", schema_file.stem),
                    "version": schema_data.get("version", "1.0.0"),
                    "description": schema_data.get("description", ""),
                }
            )

    return schemas


def save_schema(schema_data: dict[str, Any], overwrite: bool = False) -> Path:
    """
    Persist a schema definition to disk after validation.

    Args:
        schema_data: Schema definition payload
        overwrite: Allow overwriting existing schema

    Returns:
        Path to the saved schema file
    """
    schema_model = BaseSchema(**schema_data)
    target_path = SCHEMAS_DIR / f"{schema_model.name}.yaml"

    if target_path.exists() and not overwrite:
        raise FileExistsError(
            f"Schema '{schema_model.name}' already exists. Overwrite bayrağını true yapın."
        )

    with open(target_path, "w", encoding="utf-8") as f:
        yaml.safe_dump(
            schema_model.model_dump(mode="json", exclude_none=True),
            f,
            allow_unicode=True,
            sort_keys=False,
        )

    return target_path
