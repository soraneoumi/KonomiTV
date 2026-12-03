
# Type Hints を指定できるように
# ref: https://stackoverflow.com/a/33533514/17124142
from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any, cast

from tortoise import fields
from tortoise.fields import Field as TortoiseField
from tortoise.models import Model as TortoiseModel


if TYPE_CHECKING:
    from app.models.AccountLink import AccountLink
    from app.models.BlueskyAccount import BlueskyAccount
    from app.models.Capture import CaptureFavorite, CaptureTag
    from app.models.TwitterAccount import TwitterAccount


class User(TortoiseModel):

    # データベース上のテーブル名
    class Meta(TortoiseModel.Meta):
        table: str = 'users'

    id = fields.IntField(primary_key=True)
    name = fields.TextField()
    password = fields.TextField()
    is_admin = fields.BooleanField()
    client_settings = cast(TortoiseField[dict[str, Any]], fields.JSONField(default={}, encoder=lambda x: json.dumps(x, ensure_ascii=False)))  # type: ignore
    capture_favorites: fields.ReverseRelation[CaptureFavorite]
    capture_tags: fields.ReverseRelation[CaptureTag]
    twitter_accounts: fields.ReverseRelation[TwitterAccount]
    bluesky_accounts: fields.ReverseRelation[BlueskyAccount]
    account_links: fields.ReverseRelation[AccountLink]
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)
