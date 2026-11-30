"""Helpers for merging hand-maintained reciter metadata into generated records."""

from __future__ import annotations

import json
from typing import Any


def _unique(items: list[Any]) -> list[Any]:
    """Keep the first occurrence of each JSON-compatible value."""
    result: list[Any] = []
    seen: set[str] = set()
    for item in items:
        key = json.dumps(item, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        if key not in seen:
            seen.add(key)
            result.append(item)
    return result


def merge_manual_reciters(
    generated: list[dict[str, Any]], manual: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Merge manual records without dropping curated values or duplicating IDs.

    Generated records stay in their original order. New manual records are
    appended; on an ID collision, non-empty manual fields are authoritative,
    while source lists are unioned so a generator refresh cannot erase either
    recording source.
    """
    result = [json.loads(json.dumps(entry)) for entry in generated]
    by_id: dict[str, dict[str, Any]] = {}
    for entry in result:
        reciter_id = entry.get("id")
        if not isinstance(reciter_id, str) or not reciter_id:
            raise ValueError("generated reciter has a missing or invalid id")
        if reciter_id in by_id:
            raise ValueError(f"duplicate generated reciter id: {reciter_id}")
        by_id[reciter_id] = entry

    seen_manual: set[str] = set()
    for manual_entry in manual:
        reciter_id = manual_entry.get("id")
        if not isinstance(reciter_id, str) or not reciter_id:
            raise ValueError("manual reciter has a missing or invalid id")
        if reciter_id in seen_manual:
            raise ValueError(f"duplicate manual reciter id: {reciter_id}")
        seen_manual.add(reciter_id)

        existing = by_id.get(reciter_id)
        if existing is None:
            appended = json.loads(json.dumps(manual_entry))
            result.append(appended)
            by_id[reciter_id] = appended
            continue

        for key, value in manual_entry.items():
            if key == "sources" and isinstance(value, dict):
                generated_sources = existing.setdefault("sources", {})
                for source_key, source_value in value.items():
                    current = generated_sources.get(source_key)
                    if isinstance(current, list) and isinstance(source_value, list):
                        generated_sources[source_key] = _unique(current + source_value)
                    elif source_value not in (None, [], {}):
                        generated_sources[source_key] = json.loads(json.dumps(source_value))
            elif value not in (None, [], {}):
                existing[key] = json.loads(json.dumps(value))

    return result


def mark_reciters_active(path: Any, reciter_ids: set[str]) -> None:
    """Activate IDs only after the caller has successfully written a gallery."""
    from pathlib import Path

    registry_path = Path(path)
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    by_id = {entry["id"]: entry for entry in registry}
    missing = reciter_ids - set(by_id)
    if missing:
        raise ValueError(f"cannot activate reciters missing from registry: {sorted(missing)}")
    for reciter_id in reciter_ids:
        by_id[reciter_id]["active"] = True
    registry_path.write_text(
        json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
