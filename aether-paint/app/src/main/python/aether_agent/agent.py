"""Trusted local planner helpers. Never execute model-generated Python code."""
import json

ALLOWED = {"create_layer", "draw_path", "set_brush", "undo"}

def validate_plan(raw):
    data = json.loads(raw)
    if not isinstance(data, dict) or not isinstance(data.get("operations"), list):
        raise ValueError("Expected an operations list")
    if len(data["operations"]) > 100:
        raise ValueError("Operation budget exceeded")
    for op in data["operations"]:
        if not isinstance(op, dict) or op.get("type") not in ALLOWED:
            raise ValueError("Unsupported drawing operation")
    return data
