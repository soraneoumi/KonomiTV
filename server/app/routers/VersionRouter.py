
from typing import Any

from fastapi import APIRouter

from app import schemas
from app.config import Config
from app.constants import VERSION
from app.utils import GetPlatformEnvironment


# ルーター
router = APIRouter(
    tags = ['Version'],
    prefix = '/api/version',
)


@router.get(
    '',
    summary = 'バージョン情報取得 API',
    response_description = 'KonomiTV サーバーのバージョンなどの情報。',
    response_model = schemas.VersionInformation,
)
async def VersionInformationAPI():
    """
    KonomiTV サーバーのバージョン情報と、バックエンドの種類、稼働環境などを取得する。
    """

    # サーバーが稼働している環境を取得
    environment = GetPlatformEnvironment()

    result: dict[str, Any] = {
        'version': VERSION,
        'environment': environment,
        'backend': Config().general.backend,
        'encoder': Config().general.encoder,
    }
    return result
