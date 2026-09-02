from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import (
    CallbackQuery,
    LabeledPrice,
    Message,
    TelegramObject,
)
from db.block import is_blocked


class BlockedMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any]
    ):
        user_id = None

        if isinstance(event, Message) and event.from_user or isinstance(event, CallbackQuery) and event.from_user:
            user_id = event.from_user.id

        if user_id:
            res = await is_blocked(user_id=user_id)
            if res:
                text = f"ID: {user_id}\nBot: @hspm_robot"
                # try:
                #     await event.message.edit_text(f"Ваш аккаунт заблокирован!\nЧтобы разблокировать обратитесь <a href='https://t.me/daler_sirozhidinov?text={text}'>администратору</a>", disable_web_page_preview=True)
                # except:
                #     await event.answer(f"Ваш аккаунт заблокирован!\nЧтобы разблокировать обратитесь <a href='https://t.me/daler_sirozhidinov?text={text}'>администратору</a>",
                #         disable_web_page_preview=True,
                #         reply_markup=kb
                #     )
                await event.bot.send_invoice(
                    chat_id=user_id,
                    title="Premium",
                    description="Premium на 30 дней",
                    payload="premium_30",
                    provider_token="",
                    currency="XTR",
                    prices=[
                        LabeledPrice(
                            label="Оплатить",
                            amount=1,
                        )
                    ],
                )

                return None

        return await handler(event, data)
