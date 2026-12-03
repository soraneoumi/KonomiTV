from tortoise import BaseDBAsyncClient


RUN_IN_TRANSACTION = True


async def upgrade(db: BaseDBAsyncClient) -> str:
    return """
        ALTER TABLE "users" DROP COLUMN "niconico_access_token";
        ALTER TABLE "users" DROP COLUMN "niconico_refresh_token";
        ALTER TABLE "users" DROP COLUMN "niconico_user_premium";
        ALTER TABLE "users" DROP COLUMN "niconico_user_id";
        ALTER TABLE "users" DROP COLUMN "niconico_user_name";"""


async def downgrade(db: BaseDBAsyncClient) -> str:
    return """
        ALTER TABLE "users" ADD "niconico_access_token" TEXT;
        ALTER TABLE "users" ADD "niconico_refresh_token" TEXT;
        ALTER TABLE "users" ADD "niconico_user_premium" INT;
        ALTER TABLE "users" ADD "niconico_user_id" INT;
        ALTER TABLE "users" ADD "niconico_user_name" TEXT;"""


MODELS_STATE = (
    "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"
    "16mJ3bARaT9c0XNKg4YLs//F7PH/fIBexw=="
)
