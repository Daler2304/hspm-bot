from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, CallbackQuery, Message, InlineKeyboardMarkup, InlineKeyboardButton
from typing import Any, Callable, Dict, Awaitable

from config import ADMIN_ID
from db.queries import agreement, register_user, set_agreement, get_user
from keyboard.agreement import agreement_keyboard


class AgreementMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ):
        user_id = None

        # --- если сообщение ---
        if isinstance(event, Message) and event.from_user:
            user_id = event.from_user.id
            user = await get_user(user_id=user_id)
            if not user:
                parts = event.text.split(" ")
                if len(parts) == 2 and str(user_id) != parts[1]:
                    ref_id = parts[1]

                else:
                    ref_id = ADMIN_ID

                data = {
                    "user_id": user_id,
                    "first_name": event.from_user.first_name,
                    "last_name": event.from_user.last_name,
                    "username": event.from_user.username,
                    "ref_id": ref_id,
                }
                await register_user(data)
                kb = InlineKeyboardMarkup(
                    inline_keyboard=[
                        [
                            InlineKeyboardButton(
                                text=f"👤 {event.from_user.first_name}",
                                url=f"tg://user?id={event.from_user.id}"
                            )
                        ]
                    ]
                )
                await event.bot.send_message(
                    chat_id=ref_id,
                    text="По вашей ссылке присоединился новый пользователь:",
                    reply_markup=kb
                )

        # --- если callback query ---
        elif isinstance(event, CallbackQuery) and event.from_user:
            user_id = event.from_user.id
            user = await get_user(user_id=user_id)
            if not user:
                ref_id = ADMIN_ID

                data = {
                    "user_id": user_id,
                    "first_name": event.from_user.first_name,
                    "last_name": event.from_user.last_name,
                    "username": event.from_user.username,
                    "ref_id": ref_id,
                }
                await register_user(data)


            # --- кнопки соглашения ---
            if event.data == "accept_agreement":
                await set_agreement(user_id=user_id, value=True)
                return await handler(event, data)
            elif event.data == "reject_agreement":
                await event.message.edit_text(
                    "❌ Вы отказались от пользовательского соглашения\n\n"
                    "Если вы передумаете — просто начните диалог заново и подтвердите согласие."
                )
                return None

        # --- проверка принятия соглашения ---
        if user_id:
            res = await agreement(user_id=user_id)
            if not res:
                try:
                    await event.message.edit_text(
                        "Перед началом работы, пожалуйста, ознакомьтесь с "
                        "<a href='https://telegra.ph/Polzovatelskoe-soglashenie-bota-hspm-robot-02-07'>"
                        "Пользовательским соглашением</a>\n\n"
                        "Продолжая пользоваться ботом, вы подтверждаете согласие с его условиями",
                        reply_markup=agreement_keyboard(),
                        disable_web_page_preview=True
                    )
                except Exception as e:
                    await event.answer(
                        "Перед началом работы, пожалуйста, ознакомьтесь с "
                        "<a href='https://telegra.ph/Polzovatelskoe-soglashenie-bota-hspm-robot-02-07'>"
                        "Пользовательским соглашением</a>\n\n"
                        "Продолжая пользоваться ботом, вы подтверждаете согласие с его условиями",
                        reply_markup=agreement_keyboard(),
                        disable_web_page_preview=True
                    )

                return None

        # --- если соглашение принято или callback accept_agreement, продолжаем chain ---
        return await handler(event, data)
