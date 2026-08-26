from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery, TelegramObject
from typing import Callable, Awaitable, Dict, Any
from datetime import datetime, timezone
from db.queries import set_last_activity, set_click_count

class LastActivityMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ):
        user_id = None

        if isinstance(event, Message) and event.from_user:
            user_id = event.from_user.id

        elif isinstance(event, CallbackQuery) and event.from_user:
            user_id = event.from_user.id

        if user_id:
            await set_last_activity(
                user_id=user_id,
                last_activity=datetime.now(timezone.utc),
            )

            await set_click_count(user_id=user_id)

        return await handler(event, data)
