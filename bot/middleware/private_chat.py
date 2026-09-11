from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject


class PrivateChatMiddleware(BaseMiddleware):

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:

        if isinstance(event, Message) and event.chat.type != "private":
            await event.delete()
            return

        elif isinstance(event, CallbackQuery):
            if event.message is None:
                return

            if event.message.chat.type != "private":
                await event.answer(text="Перейдите в личный чат бота", show_alert=True)
                return


        return await handler(event, data)
