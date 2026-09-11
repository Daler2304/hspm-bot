from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware, html
from aiogram.types import CallbackQuery, Message
from config import (
    FORMS,
    IMT_DAY,
    IMT_EVENING,
    IMT_MAGISTER,
    IPTO_DAY,
    IPTO_EVENING,
    IPTO_MAGISTER,
)
from db.queries import get_user_group
from keyboard.main import main_menu
from keyboard.study_form import study_form

# callback-и, которые относятся к выбору формы/института/группы
INSTITUTE_CALLBACKS = {"imt", "ipto", "back_to_institutes", "back_to_study_form"}
GROUP_CALLBACKS = set(IMT_EVENING + IPTO_EVENING + IMT_DAY + IMT_MAGISTER + IPTO_DAY + IPTO_MAGISTER + FORMS)  # все названия групп из конфига
REGISTRATION_CALLBACKS = INSTITUTE_CALLBACKS.union(GROUP_CALLBACKS)

ALLOWED_COMMANDS = {"/start"}


class GroupCheckMiddleware(BaseMiddleware):
    def __init__(self):
        super().__init__()

    async def __call__(
        self,
        handler: Callable[[Any, dict[str, Any]], Awaitable[Any]],
        event: Message | CallbackQuery,
        data: dict[str, Any]
    ):
        user_id = event.from_user.id

        # получаем группу из БД
        try:
            group_name = await get_user_group(user_id)
        except Exception as e:
            # при ошибке БД — лучше позволить handlers обработать (или logging)
            group_name = None
            print(e)

        # --- Сценарий 1: группа уже есть ---
        if group_name:
            # если пользователь прислал /start — просто показываем главное меню и не пускаем дальше
            if isinstance(event, Message):
                text = (event.text or "").strip()
                if text.split() and text.split()[0] in ALLOWED_COMMANDS:
                    await event.answer(
                        f"📃{html.bold('Главное меню')}",
                        reply_markup=main_menu()
                    )
                    return None  # не вызываем handler для /start

            # если пользователь нажал callback, который относится к регистрации (институт/группа),
            # не показываем институты/группы — отправляем главное меню
            if isinstance(event, CallbackQuery):
                data_value = event.data or ""
                if data_value in REGISTRATION_CALLBACKS:
                    await event.message.edit_text(
                        f"📃{html.bold('Главное меню')}",
                        reply_markup=main_menu()
                    )
                    return None  # блокируем дальнейшую обработку регистрационных callback'ов

            # во всех остальных случаях — группа есть, разрешаем обработку (handler выполнится)
            data["group_name"] = group_name
            return await handler(event, data)

        # --- Сценарий 2: группы нет ---
        # разрешаем только /start (Message) и регистрационные callback'ы (институты и группы)
        if isinstance(event, Message):
            text = (event.text or "").strip()
            if text.split() and text.split()[0] in ALLOWED_COMMANDS:
                return await handler(event, data)

            # остальные тексты блокируем и показываем выбор института
            await event.answer(
                f"{html.bold('Выберите форму обучения ')}💡",
                reply_markup=study_form()
            )
            return None

        if isinstance(event, CallbackQuery):
            data_value = event.data or ""
            # разрешаем только callbacks для регистрации (институты и группы)
            if data_value in REGISTRATION_CALLBACKS:
                return await handler(event, data)

            # все остальные callback'ы — redirect на выбор института
            await event.message.edit_text(
                f"{html.bold('Выберите институт ')}💡",
                reply_markup=study_form()
            )
            return None
        return None
