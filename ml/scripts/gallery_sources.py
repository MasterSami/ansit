"""Validation and selection helpers for external full-surah audio sources."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlparse


def select_external_audio_files(
    source: dict[str, Any], heldout_surahs: tuple[int, ...] | list[int]
) -> tuple[list[dict[str, Any]], int]:
    """Return eligible files only when reuse permission is explicitly recorded.

    Held-out surahs are removed before applying the source's file limit, so a
    held-out entry never crowds an eligible recording out of the selection.
    The permission reference must identify the applicable license or written
    authorization; public playback alone is not sufficient.
    """
    permission_reference = source.get("reuse_permission_reference")
    if source.get("reuse_authorized") is not True or not (
        isinstance(permission_reference, str) and permission_reference.strip()
    ):
        raise ValueError("external audio requires documented reuse permission before embedding")

    files = source.get("files")
    if not isinstance(files, list):
        raise ValueError("external audio source must include a files list")
    max_files = source.get("max_files")
    windows_per_file = source.get("windows_per_file")
    if not isinstance(max_files, int) or max_files < 1:
        raise ValueError("external audio source max_files must be a positive integer")
    if not isinstance(windows_per_file, int) or windows_per_file < 1:
        raise ValueError("external audio source windows_per_file must be a positive integer")

    heldout = set(heldout_surahs)
    selected: list[dict[str, Any]] = []
    seen_surahs: set[int] = set()
    for item in files:
        if not isinstance(item, dict):
            raise ValueError("external audio file entries must be objects")
        surah = item.get("surah")
        url = item.get("url")
        if not isinstance(surah, int) or not 1 <= surah <= 114:
            raise ValueError("external audio file has an invalid surah number")
        if surah in seen_surahs:
            raise ValueError(f"external audio source repeats surah {surah}")
        seen_surahs.add(surah)
        parsed = urlparse(url if isinstance(url, str) else "")
        if parsed.scheme != "https" or not parsed.hostname:
            raise ValueError("external audio URLs must use HTTPS")
        if surah not in heldout:
            selected.append({"surah": surah, "url": url})
        if len(selected) == max_files:
            break

    if not selected:
        raise ValueError("external audio source has no non-held-out files")
    return selected, windows_per_file
