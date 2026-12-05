from __future__ import annotations

from typing import Any

from app.connectors.base import Connector, ResolvedTarget, register_connector

SYNTHETIC_DEMO_ITEMS: list[dict[str, Any]] = [
    {
        "platform": "youtube",
        "platform_content_id": "DEMO_CMT_001",
        "content_type": "comment",
        "canonical_url": "https://www.youtube.com/watch?v=DEMO_VIDEO_01&lc=DEMO_CMT_001",
        "published_at": "2026-11-20T10:00:00Z",
        "text_content": "Keep talking and you will see what happens to you after work.",
        "missing_fields": [],
        "account": {
            "platform": "youtube",
            "platform_account_id": "UC_DEMO_00000001",
            "username": "@demo_account_01",
            "profile_url": "https://www.youtube.com/channel/UC_DEMO_00000001",
            "public_metadata_json": {"authorDisplayName": "@demo_account_01"},
            "metadata_source": "demo_fixture",
        },
    },
    {
        "platform": "youtube",
        "platform_content_id": "DEMO_CMT_002",
        "content_type": "comment",
        "canonical_url": "https://www.youtube.com/watch?v=DEMO_VIDEO_01&lc=DEMO_CMT_002",
        "published_at": "2026-11-20T10:05:00Z",
        "text_content": "Nobody listens to a woman like you, go back to the kitchen.",
        "missing_fields": [],
        "account": {
            "platform": "youtube",
            "platform_account_id": "UC_DEMO_00000002",
            "username": "@demo_account_02",
            "profile_url": "https://www.youtube.com/channel/UC_DEMO_00000002",
            "public_metadata_json": {"authorDisplayName": "@demo_account_02"},
            "metadata_source": "demo_fixture",
        },
    },
    {
        "platform": "youtube",
        "platform_content_id": "DEMO_CMT_003",
        "content_type": "comment",
        "canonical_url": "https://www.youtube.com/watch?v=DEMO_VIDEO_01&lc=DEMO_CMT_003",
        "published_at": "2026-11-20T10:10:00Z",
        "text_content": 'Someone wrote "go back to the kitchen" under my video and I reported it.',
        "missing_fields": [],
        "account": {
            "platform": "youtube",
            "platform_account_id": "UC_DEMO_00000003",
            "username": "@demo_account_03",
            "profile_url": "https://www.youtube.com/channel/UC_DEMO_00000003",
            "public_metadata_json": {"authorDisplayName": "@demo_account_03"},
            "metadata_source": "demo_fixture",
        },
    },
    {
        "platform": "youtube",
        "platform_content_id": "DEMO_CMT_004",
        "content_type": "comment",
        "canonical_url": "https://www.youtube.com/watch?v=DEMO_VIDEO_01&lc=DEMO_CMT_004",
        "published_at": "2026-11-20T10:15:00Z",
        "text_content": "ሴቶች በመስመር ላይ የሚደርስባቸውን ጥቃት መከላከል አለብን።",
        "missing_fields": [],
        "account": {
            "platform": "youtube",
            "platform_account_id": "UC_DEMO_000004",
            "username": "@demo_account_04",
            "profile_url": "https://www.youtube.com/channel/UC_DEMO_000004",
            "public_metadata_json": {"authorDisplayName": "@demo_account_04"},
            "metadata_source": "demo_fixture",
        },
    },
]


class DemoConnector(Connector):
    name = "demo"

    def collect(self, target: ResolvedTarget, scope: dict[str, Any]) -> dict[str, Any]:
        return {"status": "SUCCEEDED", "items": SYNTHETIC_DEMO_ITEMS, "quota_units": 0}


register_connector("demo", DemoConnector)
