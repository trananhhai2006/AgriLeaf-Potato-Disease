"""Validate report fields before creating directories or processing images."""

import json
import re
from pathlib import Path


def load_metadata(path: Path) -> dict:
    try:
        meta = json.loads(path.read_bytes())
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON at line {exc.lineno}, column {exc.colno}") from exc
    if not isinstance(meta, dict) or not isinstance(meta.get("members"), list):
        raise TypeError('Expected an object with a "members" list.')
    if not meta["members"]:
        raise ValueError("Add at least one member.")
    if "group" in meta:
        if not isinstance(meta["group"], str):
            raise TypeError("Optional group must be a string.")
        meta["group"] = meta["group"].strip()
        if meta["group"] and not re.fullmatch("[0-9]+", meta["group"]):
            raise ValueError("Use digits for the optional group.")
    for i, member in enumerate(meta["members"]):
        for key in ("name", "role"):
            if not isinstance(member, dict) or not isinstance(member.get(key), str):
                raise TypeError(
                    f'members[{i}].{key} must be a string. Keep the field names, '
                    'e.g. {"name":"Your name","role":"M1"}.'
                )
            member[key] = member[key].strip()
            if not member[key]:
                raise ValueError(f"members[{i}].{key} cannot be blank.")
    return meta
