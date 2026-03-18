from __future__ import annotations

import asyncio
import re
from dataclasses import dataclass
from typing import Any, Optional

from yandex_music import Client


@dataclass(frozen=True)
class TrackInfo:
    title: str
    artist: str
    duration: str  # "m:ss"
    duration_ms: Optional[int] = None


_TRACK_ID_RE = re.compile(r"/track/(\d+)")
_TRACK_ID_Q_RE = re.compile(r"(?:^|[?&])trackId=(\d+)")


def extract_track_id(url: str) -> Optional[str]:
    url = url.strip()
    m = _TRACK_ID_RE.search(url)
    if m:
        return m.group(1)
    m = _TRACK_ID_Q_RE.search(url)
    if m:
        return m.group(1)
    return None


def _format_mmss_from_seconds(seconds: float) -> str:
    total = int(round(seconds))
    minutes, sec = divmod(max(total, 0), 60)
    return f"{minutes}:{sec:02d}"


def _duration_ms_to_mmss(duration_ms: int) -> str:
    seconds = duration_ms / 1000.0
    return _format_mmss_from_seconds(seconds)


# Client makes requests to Yandex Music API (unofficial/embedded).
# Creating it once keeps things faster.
_client = Client(language="ru")


def _fetch_sync(track_url: str) -> TrackInfo:
    track_id = extract_track_id(track_url)
    if not track_id:
        raise ValueError("Не удалось извлечь id трека из ссылки")

    tracks = _client.tracks(track_id, with_positions=False)
    if not tracks:
        raise RuntimeError("Трек не найден")

    t = tracks[0]

    title = getattr(t, "title", None)
    if not title:
        raise RuntimeError("Не удалось извлечь название трека")

    artists: list[str] = []
    for a in getattr(t, "artists", []) or []:
        name = getattr(a, "name", None)
        if name:
            artists.append(name)

    artist = ", ".join(artists) if artists else "Unknown artist"

    duration_ms = getattr(t, "duration_ms", None)
    if duration_ms is None:
        raise RuntimeError("Не удалось извлечь длительность трека")

    return TrackInfo(
        title=title,
        artist=artist,
        duration=_duration_ms_to_mmss(int(duration_ms)),
        duration_ms=int(duration_ms),
    )


async def fetch_yandex_track_info(track_url: str, *, session: Any = None) -> TrackInfo:
    # Library call is synchronous; offload it to thread to avoid blocking aiogram.
    return await asyncio.to_thread(_fetch_sync, track_url)

