from __future__ import annotations

from typing import Any

from jsonschema import Draft7Validator


def _build_state_json_schema(spec: dict[str, Any]) -> dict[str, Any]:
	state_schema = spec.get("state_schema", {})
	if not isinstance(state_schema, dict):
		raise ValueError("state_schema must be an object in spec")

	return {
		"$schema": "http://json-schema.org/draft-07/schema#",
		"type": "object",
		"required": state_schema.get("required", []),
		"properties": state_schema.get("properties", {}),
		"additionalProperties": True,
	}


def validate_query(query: str, spec: dict[str, Any]) -> None:
	query_schema = (
		spec.get("state_schema", {})
		.get("properties", {})
		.get("query", {"type": "string", "minLength": 1})
	)

	min_length = int(query_schema.get("minLength", 1))
	max_length = int(query_schema.get("maxLength", 100000))

	if not isinstance(query, str):
		raise ValueError("query must be a string")
	if len(query) < min_length:
		raise ValueError(f"query must be at least {min_length} characters")
	if len(query) > max_length:
		raise ValueError(f"query must be at most {max_length} characters")


def validate_state(state: dict[str, Any], spec: dict[str, Any]) -> None:
	schema = _build_state_json_schema(spec)
	validator = Draft7Validator(schema)
	errors = sorted(validator.iter_errors(state), key=lambda e: e.path)
	if errors:
		first = errors[0]
		path = ".".join([str(p) for p in first.path]) or "<root>"
		raise ValueError(f"State validation failed at {path}: {first.message}")

