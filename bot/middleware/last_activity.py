from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject
from db.queries import (
    get_user_profile,
    set_click_count,
    set_last_activity,
    update_user_profile,
)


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

            # Проверка актуальности данных пользователя (имя/фамилия/username)
            tg_user = event.from_user
            stored_profile = await get_user_profile(user_id)

            if stored_profile is not None:
                data_changed = (
                    stored_profile.get("first_name") != tg_user.first_name
                    or stored_profile.get("last_name") != tg_user.last_name
                    or stored_profile.get("username") != tg_user.username
                )
                if data_changed:
                    await update_user_profile(
                        user_id=user_id,
                        first_name=tg_user.first_name,
                        last_name=tg_user.last_name,
                        username=tg_user.username,
                    )

        return await handler(event, data)
