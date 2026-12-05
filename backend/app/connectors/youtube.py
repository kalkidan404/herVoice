from __future__ import annotations

from typing import Any, Optional

import httpx

from app.config import get_settings
from app.connectors.base import Connector, ResolvedTarget, register_connector

YT_API_BASE = "https://www.googleapis.com/youtube/v3"


def normalize_youtube_comment(raw: dict[str, Any], video_id: str) -> dict[str, Any]:
    snippet = raw.get("snippet") or {}
    if "topLevelComment" in snippet:
        tlc = snippet["topLevelComment"]
        cid = tlc.get("id")
        csnip = tlc.get("snippet") or {}
    else:
        cid = raw.get("id")
        csnip = snippet

    author_channel = (csnip.get("authorChannelId") or {}).get("value")
    author_name = csnip.get("authorDisplayName")
    text = csnip.get("textDisplay")
    published_at = csnip.get("publishedAt")

    missing = []
    if not author_channel:
        missing.append("authorChannelId")
    if not published_at:
        missing.append("publishedAt")
    if text is None:
        missing.append("textDisplay")

    return {
        "platform": "youtube",
        "platform_content_id": cid,
        "content_type": "comment",
        "canonical_url": f"https://www.youtube.com/watch?v={video_id}&lc={cid}" if cid else f"https://www.youtube.com/watch?v={video_id}",
        "published_at": published_at,
        "text_content": text,
        "missing_fields": missing,
        "account": {
            "platform": "youtube",
            "platform_account_id": author_channel,
            "username": author_name,
            "profile_url": f"https://www.youtube.com/channel/{author_channel}" if author_channel else None,
            "public_metadata_json": {"authorDisplayName": author_name} if author_name else {},
            "metadata_source": "youtube_data_api_v3",
        },
        "raw": raw,
    }


class YouTubeConnector(Connector):
    name = "youtube"

    def __init__(self, api_key: Optional[str] = None, client: Optional[httpx.Client] = None) -> None:
        self.api_key = api_key if api_key is not None else get_settings().youtube_api_key
        self.client = client

    def collect(self, target: ResolvedTarget, scope: dict[str, Any]) -> dict[str, Any]:
        if not self.api_key or self.api_key == "CHANGE_ME":
            return {"status": "SOURCE_UNAVAILABLE", "error_code": "YOUTUBE_API_KEY_MISSING", "items": [], "quota_units": 0}

        max_comments = min(int(scope.get("max_comments", 100)), 2000)
        units_used = 0
        items: list[dict[str, Any]] = []

        own_client = self.client is None
        client = self.client or httpx.Client(timeout=15.0)
        try:
            if target.comment_id:
                resp = client.get(
                    f"{YT_API_BASE}/comments",
                    params={"part": "snippet", "id": target.comment_id, "key": self.api_key},
                )
                units_used += 1
                if resp.status_code == 403:
                    return {"status": "QUOTA_EXCEEDED", "error_code": "YOUTUBE_FORBIDDEN_OR_QUOTA", "items": [], "quota_units": units_used}
                if resp.status_code == 404:
                    return {"status": "SOURCE_UNAVAILABLE", "error_code": "YOUTUBE_NOT_FOUND", "items": [], "quota_units": units_used}
                resp.raise_for_status()
                for c in resp.json().get("items", []):
                    items.append(normalize_youtube_comment(c, target.video_id or ""))
                return {"status": "SUCCEEDED", "items": items, "quota_units": units_used}

            if target.video_id:
                page_token: Optional[str] = None
                while len(items) < max_comments:
                    params: dict[str, Any] = {
                        "part": "snippet",
                        "videoId": target.video_id,
                        "maxResults": min(100, max_comments - len(items)),
                        "textFormat": "plainText",
                        "key": self.api_key,
                    }
                    if page_token:
                        params["pageToken"] = page_token
                    resp = client.get(f"{YT_API_BASE}/commentThreads", params=params)
                    units_used += 1
                    if resp.status_code == 403:
                        body = resp.text
                        if "commentsDisabled" in body:
                            return {"status": "SOURCE_UNAVAILABLE", "error_code": "COMMENTS_DISABLED", "items": items, "quota_units": units_used}
                        return {"status": "QUOTA_EXCEEDED", "error_code": "QUOTA_EXCEEDED", "items": items, "quota_units": units_used}
                    if resp.status_code == 404:
                        return {"status": "SOURCE_UNAVAILABLE", "error_code": "VIDEO_NOT_FOUND", "items": items, "quota_units": units_used}
                    resp.raise_for_status()
                    data = resp.json()
                    for row in data.get("items", []):
                        items.append(normalize_youtube_comment(row, target.video_id))
                    page_token = data.get("nextPageToken")
                    if not page_token:
                        break
                return {"status": "SUCCEEDED", "items": items, "quota_units": units_used}

            return {"status": "SOURCE_UNAVAILABLE", "error_code": "UNSUPPORTED_TARGET", "items": [], "quota_units": units_used}
        finally:
            if own_client:
                client.close()


register_connector("youtube", YouTubeConnector)
