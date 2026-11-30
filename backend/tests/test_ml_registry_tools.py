"""Offline tests for hand-maintained registry and external-audio helpers."""

import json
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ml" / "scripts"))
from gallery_sources import select_external_audio_files  # noqa: E402
from registry_helpers import mark_reciters_active, merge_manual_reciters  # noqa: E402

HELDOUT = (12, 19, 36, 55, 56, 67, 71, 75, 78, 87, 89, 93)


def test_manual_registry_is_preserved_and_has_unique_ids() -> None:
    manual = json.loads((ROOT / "ml/registry/manual_reciters.json").read_text(encoding="utf-8"))
    registry = json.loads((ROOT / "ml/registry/reciters.json").read_text(encoding="utf-8"))
    merged = merge_manual_reciters([], manual)

    ids = [entry["id"] for entry in merged]
    assert len(ids) == len(set(ids)) == len(manual)
    assert {"ahmad-kaseb", "islam-sobhi", "muhammad-dibirov", "omar-diaa-al-din"} <= set(ids)
    assert {
        "muhammad-ahmed-shabib",
        "mohammad-ayyub-asif",
        "mahmoud-seddik-minshawi",
    } <= set(ids)
    registry_ids = {entry["id"] for entry in registry}
    assert set(ids) <= registry_ids
    assert all(
        not next(entry for entry in registry if entry["id"] == reciter_id)["active"]
        for reciter_id in (
            "muhammad-ahmed-shabib",
            "mohammad-ayyub-asif",
            "mahmoud-seddik-minshawi",
        )
    )


def test_manual_values_merge_without_erasing_generated_sources() -> None:
    generated: list[dict[str, Any]] = [
        {
            "id": "same",
            "name_ar": "الاسم المولد",
            "sources": {"everyayah": [], "mp3quran_audio": [{"server": "https://example.test/"}]},
            "active": True,
        }
    ]
    manual: list[dict[str, Any]] = [
        {
            "id": "same",
            "name_ar": "الاسم اليدوي",
            "sources": {"mp3quran_audio": [], "external_audio": [{"provider": "manual"}]},
            "active": False,
        },
        {"id": "new", "name_ar": "قارئ جديد", "sources": {"external_audio": []}},
    ]

    merged = merge_manual_reciters(generated, manual)
    assert [entry["id"] for entry in merged] == ["same", "new"]
    assert merged[0]["name_ar"] == "الاسم اليدوي"
    assert merged[0]["active"] is False
    assert merged[0]["sources"]["mp3quran_audio"] == generated[0]["sources"]["mp3quran_audio"]
    assert merged[0]["sources"]["external_audio"] == [{"provider": "manual"}]


def test_duplicate_manual_ids_fail_loudly() -> None:
    with pytest.raises(ValueError, match="duplicate manual reciter id"):
        merge_manual_reciters([], [{"id": "same"}, {"id": "same"}])


def test_external_audio_filters_heldout_surahs_before_file_limit() -> None:
    source = {
        "reuse_authorized": True,
        "reuse_permission_reference": "https://audio.example.test/license",
        "max_files": 6,
        "windows_per_file": 6,
        "files": [
            {"surah": surah, "url": f"https://audio.example.test/{surah:03d}.mp3"}
            for surah in (18, 66, 67, 78, 79, 80, 81, 112, 113, 114)
        ],
    }
    files, windows = select_external_audio_files(source, HELDOUT)
    assert [item["surah"] for item in files] == [18, 66, 79, 80, 81, 112]
    assert windows == 6
    assert not ({item["surah"] for item in files} & set(HELDOUT))


def test_external_reciter_sources_are_blocked_until_reuse_permission_is_documented() -> None:
    manual = json.loads((ROOT / "ml/registry/manual_reciters.json").read_text(encoding="utf-8"))
    for reciter_id in (
        "muhammad-ahmed-shabib",
        "mohammad-ayyub-asif",
        "mahmoud-seddik-minshawi",
    ):
        reciter = next(entry for entry in manual if entry["id"] == reciter_id)
        source = reciter["sources"]["external_audio"][0]
        assert source["reuse_authorized"] is False
        with pytest.raises(ValueError, match="documented reuse permission"):
            select_external_audio_files(source, HELDOUT)


def test_external_audio_requires_documented_reuse_permission() -> None:
    with pytest.raises(ValueError, match="documented reuse permission"):
        select_external_audio_files(
            {
                "max_files": 1,
                "windows_per_file": 2,
                "files": [{"surah": 1, "url": "https://example.test/1.mp3"}],
            },
            HELDOUT,
        )


def test_external_audio_rejects_non_https_urls_and_repeated_surahs() -> None:
    with pytest.raises(ValueError, match="HTTPS"):
        select_external_audio_files(
            {
                "reuse_authorized": True,
                "reuse_permission_reference": "https://example.test/license",
                "max_files": 1,
                "windows_per_file": 2,
                "files": [{"surah": 1, "url": "http://example.test/1.mp3"}],
            },
            HELDOUT,
        )
    with pytest.raises(ValueError, match="repeats surah"):
        select_external_audio_files(
            {
                "reuse_authorized": True,
                "reuse_permission_reference": "https://example.test/license",
                "max_files": 3,
                "windows_per_file": 2,
                "files": [
                    {"surah": 1, "url": "https://example.test/1.mp3"},
                    {"surah": 1, "url": "https://example.test/1-again.mp3"},
                ],
            },
            HELDOUT,
        )


def test_only_successfully_selected_registry_ids_are_activated(tmp_path: Path) -> None:
    path = tmp_path / "registry.json"
    path.write_text(
        json.dumps([{"id": "built", "active": False}, {"id": "pending", "active": False}]),
        encoding="utf-8",
    )
    mark_reciters_active(path, {"built"})
    entries = json.loads(path.read_text(encoding="utf-8"))
    assert entries == [{"id": "built", "active": True}, {"id": "pending", "active": False}]
