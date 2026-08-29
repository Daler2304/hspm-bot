from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject
from db.queries import set_click_count, set_last_activity


class LastActivityMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ):
        user_id = None

        if isinstance(event, Message) and event.from_user or isinstance(event, CallbackQuery) and event.from_user:
            user_id = event.from_user.id

        if user_id:
            await set_last_activity(
                user_id=user_id,
                last_activity=datetime.now(timezone.utc),
            )

            await set_click_count(user_id=user_id)

        return await handler(event, data)
