from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Optional
from urllib.parse import parse_qs, urlparse


@dataclass
class ResolvedTarget:
    platform: str
    target_type: str  # VIDEO | CHANNEL | POST | COMMENT_THREAD | MANUAL_CAPTURE
    canonical_url: str
    video_id: Optional[str] = None
    comment_id: Optional[str] = None
    channel_id: Optional[str] = None
    status_id: Optional[str] = None


_YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be"}
_X_HOSTS = {"x.com", "www.x.com", "twitter.com", "www.twitter.com"}
_FB_HOSTS = {"facebook.com", "www.facebook.com", "m.facebook.com", "fb.watch"}
_IG_HOSTS = {"instagram.com", "www.instagram.com"}
_TT_HOSTS = {"tiktok.com", "www.tiktok.com"}
_TG_HOSTS = {"t.me", "telegram.me"}


def resolve_url(raw_url: str) -> ResolvedTarget:
    parsed = urlparse(raw_url.strip())
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("URL must use http or https with a valid host")
    host = parsed.netloc.lower().split(":")[0]

    if host in _YOUTUBE_HOSTS:
        qs = parse_qs(parsed.query)
        lc = qs.get("lc", [None])[0]
        if host == "youtu.be":
            vid = parsed.path.strip("/").split("/")[0]
            if not vid:
                raise ValueError("Missing YouTube video ID")
            return ResolvedTarget(
                platform="youtube",
                target_type="COMMENT_THREAD" if lc else "VIDEO",
                canonical_url=f"https://www.youtube.com/watch?v={vid}" + (f"&lc={lc}" if lc else ""),
                video_id=vid,
                comment_id=lc,
            )
        if parsed.path.startswith("/shorts/"):
            vid = parsed.path.split("/shorts/")[1].split("/")[0]
            if not vid:
                raise ValueError("Missing YouTube shorts ID")
            return ResolvedTarget(
                platform="youtube",
                target_type="VIDEO",
                canonical_url=f"https://www.youtube.com/watch?v={vid}",
                video_id=vid,
            )
        if parsed.path == "/watch":
            vid = qs.get("v", [None])[0]
            if not vid:
                raise ValueError("Missing v parameter on YouTube watch URL")
            return ResolvedTarget(
                platform="youtube",
                target_type="COMMENT_THREAD" if lc else "VIDEO",
                canonical_url=f"https://www.youtube.com/watch?v={vid}" + (f"&lc={lc}" if lc else ""),
                video_id=vid,
                comment_id=lc,
            )
        if parsed.path.startswith("/channel/"):
            cid = parsed.path.split("/channel/")[1].split("/")[0]
            return ResolvedTarget(
                platform="youtube",
                target_type="CHANNEL",
                canonical_url=f"https://www.youtube.com/channel/{cid}",
                channel_id=cid,
            )
        if parsed.path.startswith("/@"):
            handle = parsed.path.split("/")[1]
            return ResolvedTarget(
                platform="youtube",
                target_type="CHANNEL",
                canonical_url=f"https://www.youtube.com/{handle}",
                channel_id=handle,
            )
        raise ValueError("Unsupported YouTube URL path")

    if host in _X_HOSTS:
        m = re.match(r"^/[^/]+/status/(\d+)", parsed.path)
        if m:
            sid = m.group(1)
            return ResolvedTarget(
                platform="x",
                target_type="POST",
                canonical_url=f"https://x.com{parsed.path}",
                status_id=sid,
            )
        return ResolvedTarget(platform="x", target_type="MANUAL_CAPTURE", canonical_url=f"https://x.com{parsed.path}")

    if host in _FB_HOSTS:
        return ResolvedTarget(platform="facebook", target_type="MANUAL_CAPTURE", canonical_url=raw_url.strip())
    if host in _IG_HOSTS:
        return ResolvedTarget(platform="instagram", target_type="MANUAL_CAPTURE", canonical_url=raw_url.strip())
    if host in _TT_HOSTS:
        return ResolvedTarget(platform="tiktok", target_type="MANUAL_CAPTURE", canonical_url=raw_url.strip())
    if host in _TG_HOSTS:
        return ResolvedTarget(platform="telegram", target_type="MANUAL_CAPTURE", canonical_url=raw_url.strip())

    raise ValueError(f"Unsupported platform host: {host}")


class Connector(ABC):
    name: str

    @abstractmethod
    def collect(self, target: ResolvedTarget, scope: dict[str, Any]) -> dict[str, Any]:
        """Collect permitted public content and return normalized items + quota units."""
        ...


APPROVED_CONNECTORS: dict[str, type[Connector]] = {}


def register_connector(name: str, cls: type[Connector]) -> None:
    if name not in {"youtube", "demo", "manual"}:
        raise ValueError(f"Connector {name} is not in the approved registry")
    APPROVED_CONNECTORS[name] = cls
