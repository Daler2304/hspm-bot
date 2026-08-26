from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, CallbackQuery, Message
from typing import Any, Callable, Dict, Awaitable

from db.block import is_blocked

class BlockedMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ):
        user_id = None

        if isinstance(event, Message) and event.from_user:
            user_id = event.from_user.id

        elif isinstance(event, CallbackQuery) and event.from_user:
            user_id = event.from_user.id

        if user_id:
            res = await is_blocked(user_id=user_id)
            if res:
                text = f"Прошу разблокировать аккаунт\nID: {user_id}"
                try:
                    await event.message.edit_text(f"Ваш аккаунт заблокирован!\nЧтобы разблокировать обратитесь <a href='https://t.me/daler_sirozhidinov?text={text}'>администратору</a>", disable_web_page_preview=True)
                except Exception:
                    await event.answer(f"Ваш аккаунт заблокирован!\nЧтобы разблокировать обратитесь <a href='https://t.me/daler_sirozhidinov?text={text}'>администратору</a>", disable_web_page_preview=True)

                return None

        return await handler(event, data)


